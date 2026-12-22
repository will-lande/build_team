"""Run with: python3 -m unittest discover tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(REPO, ".claude", "hooks", "role_guard.py")
sys.path.insert(0, os.path.dirname(HOOK))
import role_guard  # noqa: E402


class RoleGuard(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = os.path.join(temp.name, "project")
        self.outside = os.path.join(temp.name, "clone")
        for folder in (self.project, self.outside):
            os.makedirs(os.path.join(folder, ".git"))

    def run_hook(self, role, tool, tool_input, project=None):
        project = project or self.project
        event = {"tool_name": tool, "tool_input": tool_input, "cwd": project}
        if role:
            event["agent_type"] = role
        return subprocess.run(
            [sys.executable, HOOK],
            input=json.dumps(event),
            capture_output=True,
            text=True,
            env={**os.environ, "CLAUDE_PROJECT_DIR": project},
        )

    def write(self, role, path, **kw):
        return self.run_hook(role, "Write", {"file_path": path}, **kw).returncode

    def bash(self, role, command):
        return self.run_hook(role, "Bash", {"command": command}).returncode

    def test_judges_write_only_their_own_files(self):
        self.assertEqual(self.write("reviewer", "review.md"), 0)
        self.assertEqual(self.write("reviewer", "logs/review-log.md"), 0)
        self.assertEqual(self.write("reviewer", os.path.join(self.project, "evals/golden.md")), 0)
        self.assertEqual(self.write("reviewer", "src/app.py"), 2)
        self.assertEqual(self.write("reviewer", "logs/../src/app.py"), 2)
        self.assertEqual(self.write("board-cto", "board/cto.md"), 0)
        self.assertEqual(self.write("board-cto", "board/cpo.md"), 2)
        self.assertEqual(self.write("security", "board/security.md"), 0)

    def test_block_message_names_role_and_allowed_files(self):
        result = self.run_hook("ceo", "Edit", {"file_path": "contracts.md"})
        self.assertEqual(result.returncode, 2)
        self.assertIn("ceo may only write decisions.md, PLAN.md", result.stderr)

    def test_builders_main_session_and_other_agents_write_freely(self):
        for role in ("engineer", "ux-designer", "devops", "tech-writer", None, "Explore"):
            self.assertEqual(self.write(role, "src/app.py"), 0, role)

    def test_scratch_clone_is_writable_by_judges(self):
        self.assertEqual(self.write("reviewer", os.path.join(self.outside, "probe.py")), 0)

    def test_worktree_and_subfolder_projects(self):
        worktree = os.path.join(self.project, ".claude", "worktrees", "m2")
        os.makedirs(worktree)
        open(os.path.join(worktree, ".git"), "w").close()  # a worktree's .git is a file
        self.assertEqual(self.write("reviewer", os.path.join(worktree, "review.md")), 0)
        self.assertEqual(self.write("reviewer", os.path.join(worktree, "src/app.py")), 2)
        nested = os.path.join(self.project, "apps", "demo")
        os.makedirs(nested)
        self.assertEqual(self.write("pm", os.path.join(nested, "PLAN.md"), project=nested), 0)

    def test_git_rules(self):
        blocked = [
            "git add -A", "git add .", "git add --all", "cd app && git add .",
            "git status\ngit add .", "git -C app add -A", "FOO=1 git add .",
            "git commit -am 'x'", "git push --force", "git push -f origin m1",
        ]
        allowed = [
            "git add src/app.py .gitignore", "git commit -m 'M1: add . and -A handling'",
            "git push origin m1", "echo 'never run git add .'", "git push --force-with-lease",
            "git commit -m \"$(cat <<'EOF'\nM1\n\ngit add .\nEOF\n)\"", "echo \"unbalanced",
        ]
        for command in blocked:
            self.assertEqual(self.bash("engineer", command), 2, command)
        for command in allowed:
            self.assertEqual(self.bash("engineer", command), 0, command)

    def test_judges_cannot_commit_but_can_inspect(self):
        self.assertEqual(self.bash("reviewer", "git commit -m x"), 2)
        self.assertEqual(self.bash("qa", "git add reviews/qa-M1.md"), 2)
        self.assertEqual(self.bash("reviewer", "git pull && git log --oneline && git diff main"), 0)
        self.assertEqual(self.bash(None, "git add ."), 0)
        self.assertEqual(self.bash("general-purpose", "git add ."), 0)

    def test_every_guarded_role_is_a_real_agent(self):
        agents = {f[:-3] for f in os.listdir(os.path.join(REPO, ".claude", "agents"))}
        self.assertEqual(set(role_guard.MAY_WRITE) | role_guard.BUILDERS, agents)


if __name__ == "__main__":
    unittest.main()
