# Review: webring-input

Verdict: APPROVED. No blockers.

Evidence:
- demo_data.EXTRA_HOMESTEADS has 9 entries in 3 clusters, and each cluster spans three different Neighbourhoods. The clusters are fabrication (QuarterMile, SiliconSwamp, DustyAttic), urban exploration (ScenicRoute, DustyAttic, ObscurityDept) and late-night projects (PwnagePlaza, MoshPit, HungryHollow). Every customisation passes `customisation.validate` with no errors. Quality varies, from the restrained valve_vera to the garish derelict_dee. Usernames are unique, and the only tag shared with the standard 12 is "recipes".
- seed(app, with_webring_input=False) appends the extras to the existing loop. Extras are in no friendship or webring, because the friendship and webring lists reference only the original usernames. The default counts are unchanged, and seed.py makes no Bedrock call.
- reset_demo forwards the flag after check_safe, so the demo-database refusal still applies.
- The hook matches the format of reboot-the-internet.json. It is Manual, its description says MANUAL ONLY, and it names "Run The Ringmaster" as the next step.
- tests/test_seed_webring_input.py covers: default seed unchanged, 21 published Homesteads with distinct Neighbourhoods per cluster and no webring or friendship, the Bedrock guard, forwarding, refusal on a non-demo database, CLI parsing and the hook command.
- The README gets a short paragraph on the option and the two hooks.
- The classification, recommendations, bannerswap and friendships services have no diff. Coder notes record 468 passed, a rerun of the seed tests after tidy-up, and demo-database runs giving 21 and 12 Homesteads.
- The app/ diffs belong to the earlier Ringmaster work, not this change.
