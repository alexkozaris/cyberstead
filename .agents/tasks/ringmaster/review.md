# Ringmaster review

Verdict: APPROVED. No blockers.

Evidence (diff, untracked files, results.md; suites not re-run):
- Protected files: `git status` shows no change to classification.py, recommendations.py, bannerswap.py or friendships.py. requirements.txt unchanged (no new dependencies).
- Friendship behaviour: friendship services untouched. `convert_friendship_rings` only reads Friendship. Old `/neighbours/ring/...` routes redirect to the Homestead page (spec task 8.3).
- Widgets: `websites.view` uses `webrings.widgets_for`, built from accepted memberships of published sites in rings with 2+ active members, for manual and AI rings alike. The editor checkbox and the `webring_panel` form line are removed (key kept in customisation, per spec).
- Status: `MEMBERSHIP_LEFT = "left"` is a separate status and is part of the check constraint.
- Conversion: creator is `members[0]` of the sorted component, so the lowest id.
- Board: `_members_only` and `board.add_post`/`delete_post` require an accepted membership and return 404 otherwise. Delete is author-only and scoped to the ring.
- Bedrock: tests use the stub (`BEDROCK_CLIENT_FACTORY`). Seed and script make no live call. The recorded runs show 463 passed, the demo reset succeeded and the journey was walked at checkpoint 14.
- Hook: `.kiro/hooks/run-the-ringmaster.json` differs from reboot-the-internet.json only in name, description and command.
- Spelling: no American spellings found in the new templates, routes or services.
- tasks.md: tasks 1 to 12 and 14 are ticked, task 13 and its subtasks are unticked with no implementation, and the deviation notes are present.

Non-blocking: an empty untracked `alk.py` sits in the repo root. It is not part of the change and should not be committed.
