# Labelling instructions

## The task

Each line of the input file is a Bluesky user. It contains an anonymous code and a sample of their posts written between April and June 2023, joined into a single text (posts are separated by blank lines). Almost all texts are in English and refer to the United States context.

For each user you must estimate their **political leaning** on the left–right axis, based **only** on the text you receive.

## The three scores

Assign three **independent** scores between 0 and 1, with two decimals. They are not probabilities: they do not have to sum to 1.

- **left**: how much the posts express left-wing, progressive or liberal positions in the US sense (close to the Democrats or further left, support for progressive causes, criticism of Republicans and conservatives from the left).
- **right**: how much the posts express right-wing or conservative positions in the US sense (close to the Republicans or further right, support for conservative causes, criticism of Democrats and progressives from the right).
- **neutral**: how much the posts lack a left–right leaning (content without a stance, balanced information, topics on which they do not take sides).

Indicative scale: 0 = not at all; 0.5 = present but not clear-cut; 1 = clear and repeated.

## The label

The label follows from the scores, with this fixed rule:

1. take the highest score among left, right and neutral;
2. if it is at least 0.5 and higher than the other two, the label is that class (`left`, `right` or `neutral`);
3. otherwise (no score reaches 0.5, or there is a tie for the highest) the label is `unclear`.

`unclear` means the leaning cannot be told from the text: text too scarce, ambiguous or contradictory.

## Rules

- Judge the position of the **author**, not that of the people quoted. Watch out for irony, sarcasm and quotes reported in order to criticise them.
- Use only the text. Do not look up information about the accounts, do not use the web, do not make assumptions from usernames or links.
- Do not read any files other than these instructions and your input file.
- Assess each user on their own, without comparing them with the others in the batch and without trying to balance the classes.

## Output format

A JSONL file with **one line per user**, in the **same order** as the input, with **all** the codes of the input and no others:

```json
{"codice": "U12345", "left": 0.80, "right": 0.05, "neutral": 0.10, "label": "left", "reason": "repeated criticism of Republicans on abortion and guns"}
```

- `label` is one of `left`, `right`, `neutral`, `unclear`, and must follow the rule above.
- `reason` is a sentence in English of at most 20 words.
- No text outside the JSON lines.
