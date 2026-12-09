import html


def calc_counts(marks, w_ok=2.0, w_q=1.0, w_x=0.0):
    c_ok = sum(1 for m in marks if m == "√")
    c_q = sum(1 for m in marks if m == "?")
    c_x = sum(1 for m in marks if m == "×")
    score = c_ok * w_ok + c_q * w_q + c_x * w_x
    score_str = str(int(score)) if float(score).is_integer() else f"{score:.1f}"
    return c_ok, c_q, c_x, score_str


def _table_head(groups, items):
    group_cells = "".join(
        f'<th colspan="{len(g["items"])}" class="grp">{html.escape(g["unit"])}</th>'
        for g in groups
    )
    item_cells = "".join(
        f'<th class="vert"><div>{html.escape(txt)}</div></th>' for txt in items
    )
    num_cells = "".join(f'<th class="num">{i}</th>' for i in range(1, len(items) + 1))

    return f"""
    <thead>
      <tr>
        <th rowspan="4" class="col-sr">ક્રમ</th>
        <th rowspan="4" class="col-name">વિદ્યાર્થીનું નામ</th>
        <th colspan="{len(items)}" class="top-title">અભ્યાસક્રમ પ્રમાણે પ્રતિનિધિત્વરૂપ હેતુઓ (મહત્તમ :- {len(items)})</th>
        <th colspan="3" rowspan="3" class="sum-hdr">સત્રાંતે મેળવેલ<br>નિશાનીઓની સંખ્યા</th>
        <th rowspan="4" class="col-score">40 માંથી<br>મેળવેલ<br>ગુણ</th>
      </tr>
      <tr>{group_cells}</tr>
      <tr>{item_cells}</tr>
      <tr>
        {num_cells}
        <th class="num">√</th>
        <th class="num">?</th>
        <th class="num">×</th>
      </tr>
    </thead>
    """


def build_html(meta, data, rows, weights=(2.0, 1.0, 0.0), per_page=18):
    groups = data["groups"]
    items = [it for g in groups for it in g["items"]]
    thead = _table_head(groups, items)

    chunks = [rows[i : i + per_page] for i in range(0, len(rows), per_page)] or [[]]
    pages_html = []

    for p_idx, chunk in enumerate(chunks):
        body_rows = []
        for r in chunk:
            marks = r["marks"]
            c_ok, c_q, c_x, score_str = calc_counts(marks, *weights)
            mark_cells = "".join(f'<td class="m">{html.escape(m)}</td>' for m in marks)
            body_rows.append(
                f"<tr>"
                f'<td class="sr">{r["sr"]}</td>'
                f'<td class="nm">{html.escape(r["name"])}</td>'
                f"{mark_cells}"
                f'<td class="m">{c_ok}</td>'
                f'<td class="m">{c_q}</td>'
                f'<td class="m">{c_x}</td>'
                f'<td class="m"><b>{score_str}</b></td>'
                f"</tr>"
            )

        header_block = ""
        if p_idx == 0:
            header_block = f"""
            <div class="title1">પરિશિષ્ટ - A</div>
            <div class="title2">રચનાત્મક મૂલ્યાંકન</div>
            <div class="meta">
              <span>ધોરણ અને વર્ગ :- <b>{html.escape(meta["std_div"])}</b></span>
              <span>વિષય :- <b>{html.escape(meta["subject"])}</b></span>
              <span>સત્ર :- <b>{html.escape(meta["satra"])}</b></span>
              <span>વર્ષ :- <b>{html.escape(meta["year"])}</b></span>
            </div>
            """

        school_line = (
            f'<div class="school">{html.escape(meta["school"])}</div>'
            if p_idx == 0 and meta.get("school")
            else ""
        )

        signs_block = ""
        if p_idx == len(chunks) - 1:
            signs_block = """
            <div class="signs">
              <div>વિષય શિક્ષકની સહી</div>
              <div>આચાર્યની સહી/સિક્કા</div>
            </div>
            """

        pages_html.append(
            f'<section class="page">{school_line}{header_block}'
            f'<table>{thead}<tbody>{"".join(body_rows)}</tbody></table>'
            f"{signs_block}</section>"
        )

    return f"""<!doctype html>
<html lang="gu">
<head>
<meta charset="utf-8">
<style>
  @page {{ size: A4 portrait; margin: 8mm; }}
  body {{ font-family: "Noto Sans Gujarati", "Nirmala UI", sans-serif; margin: 0; color: #111; }}
  .page {{ page-break-after: always; }}
  .page:last-child {{ page-break-after: auto; }}
  .school {{ text-align: center; font-size: 11px; font-weight: 600; margin-bottom: 2px; }}
  .title1, .title2 {{ text-align: center; font-weight: 700; }}
  .title1 {{ font-size: 13px; }}
  .title2 {{ font-size: 15px; margin-bottom: 6px; }}
  .meta {{ display: flex; justify-content: space-between; font-size: 11px; margin-bottom: 6px; }}
  table {{ width: 100%; border-collapse: collapse; table-layout: fixed; }}
  th, td {{ border: 1px solid #222; padding: 2px; text-align: center; font-size: 9.5px; }}
  .col-sr {{ width: 24px; }}
  .col-name {{ width: 125px; }}
  .col-score {{ width: 42px; }}
  .top-title {{ font-size: 11px; font-weight: 700; padding: 4px; }}
  .grp {{ font-size: 8.5px; font-weight: 700; line-height: 1.15; }}
  .vert {{ height: 145px; vertical-align: bottom; padding: 2px 1px; }}
  .vert div {{
    writing-mode: vertical-rl;
    transform: rotate(180deg);
    font-size: 7.4px;
    line-height: 1.15;
    text-align: left;
    margin: 0 auto;
    max-height: 140px;
    overflow: hidden;
  }}
  .sum-hdr {{ font-size: 8.5px; font-weight: 700; }}
  .num {{ font-size: 9px; font-weight: 700; }}
  td.nm {{ text-align: left; padding-left: 4px; white-space: nowrap; overflow: hidden; }}
  td.sr, td.m {{ height: 22px; }}
  .signs {{ display: flex; justify-content: space-between; margin-top: 28px; padding: 0 36px; font-size: 11px; font-weight: 600; }}
</style>
</head>
<body>{"".join(pages_html)}</body>
</html>"""


def html_to_pdf_bytes(html_str):
    from weasyprint import HTML

    return HTML(string=html_str).write_pdf()
