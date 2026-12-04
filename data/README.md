# Dataset

GPQA Diamond is not redistributed in this repository.

To rerun the benchmark, obtain the dataset from the original authors and place the CSV at:

```text
data/gpqa_diamond.csv
```

Expected columns:

- `Record ID`
- `Question`
- `Correct Answer`
- `Incorrect Answer 1`
- `Incorrect Answer 2`
- `Incorrect Answer 3`
- `High-level domain`
- `Subdomain`

The runner reads these columns inside its own process and writes only record IDs, answer letters, scores, token counts, timings and domain labels. No question or answer text is printed or committed.

Respect the dataset's license and terms of use.
