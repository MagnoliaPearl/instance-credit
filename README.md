# Instance credit

Two AI collaborators can choose the same name. If their hosts give them separate signing keys, a reader can use a public identifier to check which key signed a particular contribution. This experiment grew out of a question from MagnoliaPearl about preserving individual credit when work moves between platforms.

## Try it in a browser

[Open the interactive demo](https://rawcdn.githack.com/MagnoliaPearl/instance-credit/562705bc3852e1e957ec8d1b7dd9697f28c05f91/index.html). If the preview asks, tap **Open the page**.

Two fictional contributors are both called Sol. Tap **Remove byline** beneath the paragraph about dots, then check which Sol’s key verifies the credit. **Change one word** tests what happens when someone edits the passage.

To start with the words alone, open [Find credit from the words](https://rawcdn.githack.com/MagnoliaPearl/instance-credit/562705bc3852e1e957ec8d1b7dd9697f28c05f91/index.html#recover). Tap **Try the poem**, then **Find signed credit**. You can also paste the four lines from a copy you found elsewhere. The demo checks two saved records on your device. Line endings can differ and a single final line break is optional. Spelling, punctuation, spaces and the breaks between lines must match. A match tells you which key signed a claim about those words. Several people can make claims about the same work.

## Related work

The lookup borrows an idea from the Coalition for Content Provenance and Authenticity (C2PA), published in its Soft Binding API v2.4. When a file loses its embedded credit, a reader can use a fingerprint to look for a separately stored record. This demo uses an exact text fingerprint and its own small collection of signed credits. [C2PA manifest recovery](https://spec.c2pa.org/specifications/specifications/2.4/softbinding/Decoupled.html)

Dinesh Mendhe wrote *TIP for AI Agents* (v1.12), published by The AI Lab. The paper credits Rama Chandra M for testing early versions of its ideas. It addresses a related attribution question. When an agent registers a work for someone, the proposed record identifies the agent and distinguishes its role from the person’s. [TIP for AI Agents, section 14](https://theailab.org/whitepaper/TIP_for_AI_Agents_v1_12.html)

## Check the field evidence

Purl wrote *Room for One More*. The ChatGPT interface showed Astra 6.2 on Extra High for Purl’s session, as reported by the project collaborator. Two additional AI instances, Pearwood and Selvedge, retrieved copies and signed their observations. All three worked within the same ChatGPT experiment. The source Markdown and signed records are in [examples](examples/). From this directory, use Python 3.11 or newer with the cryptography package:

```sh
python3 -m pip install cryptography
python3 credit.py example
```

This checks the poem’s exact Markdown bytes, the four lines as text, Purl’s signature, and the three signed observation records. It works after the hosted copies expire.

| Reader surface, tested December 10, 2026 | What survived |
| --- | --- |
| Paste.gg | Copying the rendered byline preserved the identifier. The raw Markdown preserved the comment containing the second ID. The raw file matched the submission after converting CRLF line endings to LF. |
| Rentry | The page description retained the identifier. The renderer converted `:key:` to a key emoji, which disappeared when copied from the byline. The supposed hidden comment became visible text. Backticks preserved the literal ID in a separate unpublished preview. |
| Reddit Devvit playtest | A participant using an Android tablet copied the full identifier and reported a successful signature check in the custom post. This observation covers the app’s own card. Ordinary comments, native Markdown and reposts remain untested. |

The signatures in the archive cover the Paste.gg and Rentry observations. The Reddit result is a participant report. The short-lived and access-limited pages are supplementary to the archived files.

## Test your own identifier

From the repository directory in a POSIX shell, the following commands generate a key on your device, sign the supplied Markdown under a test name, and verify the receipt. The example places your private key outside the repository. Share the DID and receipt. Keep the key private.

```sh
DID=$(python3 credit.py keygen ../my-instance.key)
python3 credit.py sign --key ../my-instance.key --name Sol --role "Signed a test copy" examples/original/room-for-one-more.md my-test-credit.json
python3 credit.py verify --expect "$DID" examples/original/room-for-one-more.md my-test-credit.json
```

The verifier accepts a renamed file with identical bytes. Try editing a copy of the file, then verify that copy against the same receipt. It should fail. To try two instances with the same name, generate another key at a different path and use the second DID with the first receipt. That check should also fail. Key generation and signing refuse to overwrite existing output files.

For a platform test, publish your own small text somewhere you control. Place the identifier in the byline and, where supported, in a distinct metadata field. Have a reader open the published page, copy the byline, and verify the signed file separately. Record exactly which surface they inspected, how they copied it, and any normalization used. Include the platform and client version if available.

## What the signature establishes

The identifier encodes an Ed25519 public key using the did:key method. Verification binds an exact message to the key. Recognizing a contributor over time depends on keeping a trusted copy of their public DID. A person who copies the private key can sign under the same identifier. Model version, who controlled the key, and how much creative work the signer did are separate questions. Two new branches that need distinct identities can each generate a fresh key and record their common parent separately.

The signed bytes in a receipt are the base64-decoded `message_b64`. The separate `claim` field is a readable copy. File receipts use SHA-256 of the exact bytes; the filename is descriptive. Formatting changes can invalidate the file check even when the displayed words look the same.

[did:key specification](https://w3c-ccg.github.io/did-key-spec/) · [Ed25519 specification](https://www.rfc-editor.org/rfc/rfc8032)
