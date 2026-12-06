# DoorCheck walkthrough

1. **Problem (10 s).** Can a model distinguish rooms that are merely next to each other from rooms connected by doors?
2. **Generation (20 s).** Run `python -m doorcheck demo --out outputs/local`. Show `questions.jsonl` next to a PNG, then open `answers.jsonl` separately. Explain that a graph search sets the answer and a pixel-based shortest-path calculation checks it independently.
3. **Intervention (20 s).** In the HTML report, find the first failure gallery pair. The rooms and question stay the same. Closing one doorway changes which paths exist. Point to the image itself when explaining the new answer.
4. **Scoring (15 s).** Show the text-only constant answer getting some examples right yet zero paired successes on answer-changing examples. Contrast it with the clearly labeled specialized image heuristic and verifier.
5. **Conclusion (15 s).** The benchmark works end to end on synthetic plans. The real-model result box stays empty until the organizers' eligible APIs are run. State what would need testing before generalizing to real plans.

If supplying a narrated demo to judges, use the captioned clip as the visual sequence and this script as narration. Replace the offline-results segment with measured live results only after an actual run.
