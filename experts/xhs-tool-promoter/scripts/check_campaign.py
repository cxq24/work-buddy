"""Check local campaign prerequisites. This does not verify platform facts."""
import argparse
import json
from pathlib import Path


def check(data, root, publish=False):
    errors = []
    note = data.get('note', {})
    title, body = note.get('title', ''), note.get('body', '')
    topics = note.get('topics', [])
    if not isinstance(title, str) or not title.strip() or len(title) > 20:
        errors.append('Title must contain 1 to 20 Unicode code points. Check actual editor counting too.')
    if not isinstance(body, str) or not body.strip():
        errors.append('Body is required.')
    if not isinstance(topics, list) or not all(isinstance(t, str) for t in topics):
        errors.append('Topics must be a string list.')
        topics = []
    if isinstance(body, str) and len(body + '\n' + ' '.join(topics)) > 1000:
        errors.append('Body and topics exceed conservative 1000-character limit.')
    images = note.get('images', [])
    if not isinstance(images, list) or not 1 <= len(images) <= 18:
        errors.append('Provide 1 to 18 actual images.')
        images = []
    for image in images:
        if not isinstance(image, str):
            errors.append('Image paths must be strings.')
            continue
        path = (root / image).resolve()
        if path.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp'} or not path.is_file():
            errors.append('Missing or unsupported image file: ' + image)
        elif path.stat().st_size == 0:
            errors.append('Empty image file: ' + image)
    if publish:
        auth = data.get('authorization', {})
        if auth.get('mode') != 'publish' or not auth.get('scope') or not auth.get('evidence'):
            errors.append('Explicit publish authorization, scope and evidence are required.')
        if not data.get('account'):
            errors.append('Target account is missing.')
        product = data.get('product', {})
        association = data.get('association', {})
        if product.get('kind') not in {'minitool', 'skill'} or not product.get('platform_id'):
            errors.append('Verified product type and platform ID are required.')
        if (association.get('status') != 'verified' or not association.get('evidence')
                or not association.get('checked_at') or not association.get('product_id')
                or association.get('product_id') != product.get('platform_id')):
            errors.append('Matching product association, timestamp and evidence are required.')
        for field in ('facts', 'community', 'visuals'):
            if data.get('review', {}).get(field) is not True:
                errors.append('Review incomplete: ' + field)
        if data.get('publication', {}).get('status') not in {'not_started', 'draft'}:
            errors.append('Submission already attempted or state unresolved. Inspect platform before resubmitting.')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('campaign', type=Path)
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    data = json.loads(args.campaign.read_text(encoding='utf-8'))
    errors = check(data, args.campaign.resolve().parent, args.publish)
    print(json.dumps({'ok': not errors, 'errors': errors,
                      'limits': 'Local checks only. Actual UI, policy, association and authorization require verification.'},
                     ensure_ascii=False, indent=2))
    raise SystemExit(bool(errors))


if __name__ == '__main__':
    main()
