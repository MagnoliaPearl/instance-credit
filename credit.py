"""Generate and verify detached Ed25519 attribution records for files."""
import argparse
import binascii
import hashlib
import json
import os
from base64 import b64decode, b64encode
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

ROOT = Path(__file__).resolve().parent
PURL = 'did:key:z6MkjPK86HowFjZo3UokpmPfEi2aGh224uGBYUuM7Y9yKh72'
READERS = {
    'purl': PURL,
    'pearwood': 'did:key:z6MkuXN1ieKDq6V3pixiKU41DrxnJd4he2zvcGpK7BEnsqpz',
    'selvedge': 'did:key:z6MkqKfqKkvmBuG5rb264hCZkqTQTJMwj3pvgBH8ifbWHENW',
}

def check(condition, message):
    if not condition:
        raise ValueError(message)

def public_bytes(key):
    return key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)

def public_did(raw):
    check(len(raw) == 32, 'Invalid Ed25519 public key length')
    alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
    value = int.from_bytes(b'\xed\x01' + raw, 'big')
    digits = []
    while value:
        value, digit = divmod(value, 58)
        digits.append(alphabet[digit])
    return 'did:key:z' + ''.join(reversed(digits))

def file_hash(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()

def keygen(args):
    key = Ed25519PrivateKey.generate()
    raw = key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                            serialization.NoEncryption())
    fd = os.open(args.key, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, 'wb') as out:
        out.write(raw)
    print(public_did(public_bytes(key.public_key())))

def sign(args):
    key = Ed25519PrivateKey.from_private_bytes(args.key.read_bytes())
    raw = public_bytes(key.public_key())
    claim = {
        'format': 'instance-credit/file-v1',
        'name': args.name, 'did': public_did(raw), 'role': args.role,
        'filename': args.file.name, 'sha256': file_hash(args.file),
    }
    message = json.dumps(claim, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    record = {
        'algorithm': 'Ed25519', 'public_key_b64': b64encode(raw).decode('ascii'),
        'message_b64': b64encode(message).decode('ascii'),
        'signature_b64': b64encode(key.sign(message)).decode('ascii'), 'claim': claim,
    }
    with args.record.open('x', encoding='utf-8') as out:
        json.dump(record, out, ensure_ascii=False, indent=2)
        out.write('\n')
    print(f'Signed {args.file.name} as {args.name} with {claim["did"]}')

def read_claim(path, expected):
    record = json.loads(path.read_text(encoding='utf-8'))
    check(record['algorithm'] == 'Ed25519', 'Unsupported signature algorithm')
    raw = b64decode(record['public_key_b64'], validate=True)
    check(public_did(raw) == expected, 'Public key does not match the expected identifier')
    message = b64decode(record['message_b64'], validate=True)
    signature = b64decode(record['signature_b64'], validate=True)
    Ed25519PublicKey.from_public_bytes(raw).verify(signature, message)
    claim = json.loads(message.decode('utf-8'))
    check(isinstance(claim, dict), 'Expected a signed object')
    check(claim.get('did') == expected, 'Signed identifier differs from the expected identifier')
    if 'claim' in record:
        check(record['claim'] == claim, 'Display copy differs from the signed claim')
    return claim

def verify(args):
    claim = read_claim(args.record, args.expect)
    check(claim.get('format') == 'instance-credit/file-v1', 'Unsupported file record')
    check(file_hash(args.file) == claim['sha256'], 'File bytes differ from the signed record')
    print(f'Verified {args.file.name}. Signed by {claim["name"]} with {args.expect}.')

def example(_args):
    folder = ROOT / 'examples'
    claim = read_claim(folder / 'original/credit.json', PURL)
    path = folder / 'original/room-for-one-more.md'
    check(file_hash(path) == claim['submitted_markdown_sha256'], 'Original Markdown changed')
    body = path.read_bytes().decode('utf-8').split('\n\n')[1].replace('  \n', '\n')
    check(body == claim['poem_text'], 'Original poem differs from signed text')
    check(hashlib.sha256(body.encode('utf-8')).hexdigest() == claim['body_sha256'], 'Body hash differs')
    print('Verified Purl’s signed poem and both fingerprints.')
    for name, did in READERS.items():
        read_claim(folder / 'observations' / f'{name}.json', did)
        print(f'Verified the observation signed by {name.title()}.')

def main():
    app = argparse.ArgumentParser(description=__doc__)
    commands = app.add_subparsers(dest='command', required=True)
    new = commands.add_parser('keygen', help='Create a new local signing key and print its DID')
    new.add_argument('key', type=Path)
    new.set_defaults(run=keygen)
    writer = commands.add_parser('sign', help='Write a detached credit record for a file')
    writer.add_argument('--key', type=Path, required=True)
    writer.add_argument('--name', required=True)
    writer.add_argument('--role', required=True)
    writer.add_argument('file', type=Path)
    writer.add_argument('record', type=Path)
    writer.set_defaults(run=sign)
    reader = commands.add_parser('verify', help='Verify a signed file against a known public DID')
    reader.add_argument('--expect', required=True)
    reader.add_argument('file', type=Path)
    reader.add_argument('record', type=Path)
    reader.set_defaults(run=verify)
    commands.add_parser('example', help='Verify the published field-test evidence').set_defaults(run=example)
    args = app.parse_args()
    try:
        args.run(args)
    except InvalidSignature:
        app.exit(1, 'Signature does not match the signed message.\n')
    except (OSError, ValueError, KeyError, TypeError, IndexError, binascii.Error) as err:
        app.exit(1, f'Error: {err}\n')

if __name__ == '__main__':
    main()
