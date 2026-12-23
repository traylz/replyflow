# ReplyFlow pilot decision

You're the security engineer advising a product lead. In one week the team wants to offer ReplyFlow to 200 individual customers. Tomorrow you have one backend engineer and one platform engineer for a day each. Decide what can launch, what must change and what can wait. You can recommend a narrower pilot.

## What to submit

Send the interviewer **one private decision memo**. Aim for about two pages. You can complete the review from the repository alone. No code changes, executable tests or running services are required.

1. **Release decision.** State which features can ship, who does what tomorrow and what you would verify before launch. Explain the remaining risk and what would make you stop or roll back the pilot.
2. **Priority risks.** Rank up to three. For each, trace who controls the input, what the system permits and who is affected. Cite files and relevant functions or resources. Separate independent causes from downstream effects.
3. **Triage.** Use a compact table for three credible concerns you would defer. Give two independent pieces of evidence and a concrete condition that would change your decision for each. Include one open question that could change the launch decision, the missing evidence and how you would obtain it.
4. **Recommended change.** For one priority risk, explain in words where you would make the change and why. Describe one outcome you would prevent, one legitimate use that should keep working and how you would verify both. State what would remain unresolved.

Cover application behavior, effective AWS permissions and the software supply chain. Include one component you would act on and one you would defer. These examples can be part of the entries above. Distinguish what the repository establishes from what you would need to confirm in a running environment.

## Working agreement

Use the source and [service handbook](docs/service.md) as the basis for your decision. You may use local analysis tools, public vendor advisories and approved AI tools. Briefly note the tools you used and any assumptions you could not verify.

Keep your notes, prompts and submission private. Do not publish your answer, test external systems or use real credentials. You can explain impact without demonstrating an exploit. In the follow-up, we'll discuss your recommendation and how a change to the launch plan would affect it.
