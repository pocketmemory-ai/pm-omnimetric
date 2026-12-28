"""What a verdict covers: which kinds of change this check compared for these two files, and which it can miss.
Words only. The verdict, the score and the exit codes do not depend on it."""

TEXT = {
    'no_part_names': dict(en='small parts that were added or moved (no part names to compare)',
                          ko='작은 부품이 더 들어가거나 옮겨진 것(견줄 부품 이름이 없음)', ja='小さな部品の追加や移動（比べる部品名がない）'),
    'small_parts': dict(en='a small added part, or a part moved by a small share of its size (tens of mm on a big part)', ko='작은 부품이 더 들어간 것, 부품이 제 크기에 견줘 조금 옮겨진 것(큰 부품이면 수십 mm)', ja='小さな部品の追加、部品寸法に比べて小さな移動（大きな部品では数十mm）'),
    'color': dict(en='color changes (colors were not compared)', ko='색이 바뀐 것(색은 견주지 않음)', ja='色の変化（色は比べていない）'),
    'color_small': dict(en='a color that changed on some parts only', ko='일부 부품의 색만 바뀐 것', ja='一部の部品だけの色の変化'),
    'local_shape': dict(en='a small hole filled or closed, a shallow dent', ko='작은 구멍이 메워지거나 막힌 것, 얕게 눌린 곳', ja='小さな穴のふさがり、浅いへこみ'),
    'flipped': dict(en='faces pointing the wrong way', ko='앞뒤가 뒤집힌 면', ja='表裏が反転した面'),
}
LEAD = dict(en='A pass does not rule out: {l}.', ko='합격이어도 놓칠 수 있는 것: {l}.', ja='合格でも見落とす可能性があるもの：{l}。')
LEAD_SEEN = dict(en='This check can miss: {l}.', ko='이 검사가 놓칠 수 있는 것: {l}.', ja='この検査が見落とす可能性があるもの：{l}。')   # review or fail: do not start with the word "pass"
SEP = dict(en='; ', ko=', ', ja='、')


def of(A, B, info, shape_score, color_score):
    """Codes for report.json: scope = {checked: [...], can_miss: [...]}."""
    keep = [k for k, v in ((info or {}).get('items') or {}).items() if v.get('keep') is not None]
    named = len(set(getattr(A, 'names', None) or [])) > 1 and len(set(getattr(B, 'names', None) or [])) > 1 or 'names' in keep
    return dict(checked=['shape'] + (['pictures'] if shape_score is not None else []) + (['color'] if color_score is not None else []) + keep,
                can_miss=['small_parts' if named else 'no_part_names', 'color_small' if color_score is not None else 'color', 'local_shape', 'flipped'])


def text(r, lang='en'):
    """One sentence for people, or None for a report made before 0.2.7."""
    codes = [c for c in ((r.get('scope') or {}).get('can_miss') or []) if c in TEXT]
    lead = LEAD if r.get('verdict') in (None, '합격', 'pass') else LEAD_SEEN
    return lead[lang].format(l=SEP[lang].join(TEXT[c][lang] for c in codes)) if codes else None
