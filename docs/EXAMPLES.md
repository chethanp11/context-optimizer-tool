# Six format decisions in banking and insurance

Run these from the repository root after installing the tokenizer extra. [The script](../examples/compare.py) prints both representations for the selected example. It does not send data to a model. The expected answers below are a test plan for your application.

## 1. Missing payment holds

```sh
python examples/compare.py --encoding o200k_base --show queues --minimum 6
python examples/compare.py --encoding o200k_base --show queues --minimum 7
```

Both use [the same snapshot](../examples/queues.json). TOON saves exactly six tokens. The first run chooses TOON and the second keeps JSON. For the wire row, 15 received minus six held gives nine outside the hold queue. For ACH the hold count is unknown. Change only the null to zero in a copy. The expected ACH result changes to 12. Neither snapshot proves settlement.

## 2. Short fraud alert series

```sh
python examples/compare.py --encoding o200k_base --show list
```

Compact JSON is `[1,2,3]`. TOON is `[3]: 1,2,3`. The length marker adds two tokens. Ask for the middle count, two, and check that the reader treats the leading three as a length.

## 3. Repeated rows across 50 payment desks

```sh
python examples/compare.py --encoding o200k_base --show portfolio
```

Each row has an ID, a received count of `20 + i` and a held count of `i % 5`. Three consecutive TOON rows look like this.

```text
  D36,56,1
  D37,57,2
  D38,58,3
```

The table costs 655 JSON tokens or 410 TOON tokens. Ask for D37. The expected tuple is `D37, 57, 2, 55`. Every row shown here gives 55 after subtraction. A test that scores only the difference would miss a row selection error. Swap two rows and repeat.

## 4. Different fields in a fraud event sequence

```sh
python examples/compare.py --encoding o200k_base --show mixed
```

```json
[{"channel":"ATM"},{"alerts":20},{"reviewed":false}]
```

No two rows share a schema. Compact JSON costs 15 tokens and TOON costs 21. Ask whether the alerts have been reviewed. The explicit answer is false. Remove the last object and expect an unknown status.

## 5. Product codes, commas and missing counts

```sh
python examples/compare.py --encoding o200k_base --show codes
```

```text
items[2]{code,name,held}:
  "0012","Card, debit",0
  "0013","Card, credit",null
```

TOON takes 31 tokens versus 35 in JSON. The product with an explicit zero is the string `"0012"`. Check that both leading zeros survive, the name stays in one field and the missing credit card count stays unknown.

## 6. Nested insurance claim

```sh
python examples/compare.py --show nested
python examples/compare.py --encoding o200k_base --show nested
```

```text
claim:
  id: C7
  files[2]{type,pages}:
    bill,2
    form,1
  review:
    team: claims
    complete: false
```

TOON wins by 19 bytes and loses by one token. The claim has two files and three pages. Review is incomplete. Drop the bill and verify that the page count changes while the review status stays the same.

## Compare complete requests

Keep the model, task and answer key fixed. Count any instructions needed to describe the format. Record the predicted ID, source values, missing fields, result, retries and cost per correct completion. A round trip proves these examples decode correctly. It cannot validate a model’s interpretation.

[Interactive walkthrough](https://chethan-space.vercel.app/projects/context-optimizer-tool#compare) · [Back to the README](../README.md)
