"""What a verdict covers: which kinds of change this check compared for these two files, and which it can miss.
Words only. The verdict, the score and the exit codes do not depend on it."""

TEXT = {
    'no_part_names': dict(en='small parts that were added or moved (no part names to compare)',
                          ko='작은 부품이 더 들어가거나 옮겨진 것(견줄 부품 이름이 없음)', ja='小さな部品の追加や移動（比べる部品名がない）'),
    'small_parts': dict(en='a small part that was added or moved by a few millimetres', ko='작은 부품이 더 들어가거나 몇 mm 옮겨진 것', ja='小さな部品の追加や数mmの移動'),
    'color': dict(en='color changes (colors were not compared)', ko='색이 바뀐 것(색은 견주지 않음)', ja='色の変化（色は比べていない）'),
    'color_small': dict(en='a color that changed on some parts only', ko='일부 부품의 색만 바뀐 것', ja='一部の部品だけの色の変化'),
    'local_shape': dict(en='shallow dents and small changes on one part', ko='얕게 눌린 곳이나 한 부품의 작은 모양 변화', ja='浅いへこみや一部品の小さな形状変化'),
}
LEAD = dict(en='A pass does not rule out: {l}.', ko='합격이어도 놓칠 수 있는 것: {l}.', ja='合格でも見落とす可能性があるもの：{l}。')
SEP = dict(en='; ', ko=', ', ja='、')


def of(A, B, info, shape_score, color_score):
    """Codes for report.json: scope = {checked: [...], can_miss: [...]}."""
    keep = [k for k, v in ((info or {}).get('items') or {}).items() if v.get('keep') is not None]
    named = len(set(getattr(A, 'names', None) or [])) > 1 and len(set(getattr(B, 'names', None) or [])) > 1 or 'names' in keep
    return dict(checked=['shape'] + (['pictures'] if shape_score is not None else []) + (['color'] if color_score is not None else []) + keep,
                can_miss=['small_parts' if named else 'no_part_names', 'color_small' if color_score is not None else 'color', 'local_shape'])


def text(r, lang='en'):
    """One sentence for people, or None for a report made before 0.2.7."""
    codes = [c for c in ((r.get('scope') or {}).get('can_miss') or []) if c in TEXT]
    return LEAD[lang].format(l=SEP[lang].join(TEXT[c][lang] for c in codes)) if codes else None
