# Changelog

Package version (pip) · engine version (shown in every report). Newest first.

## 0.2.8 — STEP parts without a name, repeated names (2026-12-29) · engine 2.9.9-rd36

**0.2.7 was not published. Coming from 0.2.6, please read both sections: this one and 0.2.7 below.** The step from 0.2.6 also makes one limit stricter: a largest difference above 1% of the size of its part is now at least a "review".

- **STEP originals with parts that have no name:** a correct result could get "materials 80%" and a warning that materials were lost. A part without a name cannot be matched to a part of the result by name, so its material was counted as missing. Such materials are now left out of the material score, and the report says how many were not checked. A material that is nowhere in the result still counts as lost.
- **Repeated part names that were numbered anew:** when an original has `Tube:1`, `Tube:2` and the result calls them `Tube`, `Tube_1`, `Tube_2`, the names `Tube:2` and `Tube_2` are different parts. They were paired, so a correct result could get the distance to the next part as its largest difference (60 mm in one assembly) and fail a `--tol-mm` check. Such names are now left out of the part against part measurement; the whole-model distance still covers these parts. If a `--tol-mm` check of an assembly with repeated names failed before, please run it again.

## 0.2.7 — fewer false warnings, safer file reading, progress lines (not published on its own, included in 0.2.8) · engine 2.9.9-rd36

The six bundled example cases give the same verdicts and scores as in 0.2.6. This version removes false findings and reads more of what is in the files. One limit is stricter (next line). It does not look for more kinds of changes than 0.2.6: see "Limits" in the README for what a pass does not rule out.

**A largest difference above 1% of the size of its part is now at least a "review".** Before, the review started at about 2.4%, so a file could pass although a clear difference had been measured. The reason gives the distance and the share. The scores do not change. If you use `--fail-on review` or `gate` in a pipeline, some files that passed before now stop there.

- A pass with a largest difference above 0.5% of the part size no longer says "No visible shape difference".

**If you check USD or GLB files whose parts are placed by one array of positions (USD PointInstancer, GLB `EXT_mesh_gpu_instancing`), please check them again.** Up to 0.2.6 only the pattern parts were read, so such a file could pass although most of its parts had not been looked at. This version reads every placed part. Checks of files with many thousands of placed parts take longer.

- Long checks show what they are doing: after 5 seconds, and then every 15 seconds, one line goes to stderr (`omnimetric: measuring distances ... 35 s`). This includes `--demo` and `gate`. The verdict and the JSON on stdout and the exit codes are unchanged. `OMNIMETRIC_PROGRESS=0` turns the lines off.
- **Files outside the folder of a model are not read.** A USD, glTF, OBJ, DAE or STEP file can point to other files. When it points to a file outside its own folder (or on a network share), the check now stops with exit code 2 and names that file, instead of reading it. Files next to the model and in its subfolders work as before. For FBX read with the FBX SDK, pictures outside the folder are skipped. If a project you trust keeps its files in another folder, add `--allow-outside` or set `OMNIMETRIC_ALLOW_OUTSIDE=1` (for `gate`, `batch` and the MCP server).
- Overlapping faces: faces that were already doubled in the original are no longer reported as new when the other faces were reduced. Before, the same few doubled faces became a larger share of the smaller result and gave a false `DUPLICATE` warning and a "review". Newly doubled faces are still found.
- GLB files whose parts share one list of points and have both a material and point colors: with trimesh older than 5.2.6 the point colors of the original were lost while reading, so a correct result could get "color differs" and a "review". The colors are now kept with every trimesh version.
- The line under the verdict that says what the check can miss starts with "A pass does not rule out" only for a pass; for a review or a fail it says "This check can miss".
- When the largest difference was measured part against the same part, the reason line gives that distance too, the same as the large number on the first page. Before, it gave the smaller whole-model distance. The verdict and the scores do not change.
- Edge counts are exact on meshes with more than about 65,000 points. Before, a few edges out of half a million could be counted together.
- **STEP originals: part names are compared correctly.** (1) In a STEP assembly every part has a placement name (often only a number such as `NAUO12`) and a part name. Only the placement name was read, so a correct result that uses the part names got "part names 1%" and a "fail". The names that the result uses are now compared. (2) Names written in older text encodings (Korean CP949, Japanese Shift-JIS, Chinese GBK, Russian CP1251, Western European Latin-1) instead of UTF-8 are read; before, such names counted as lost. Names that are really missing or changed are still a "fail".
- OBJ results: materials (`usemtl`) and UVs written in the OBJ are read. Before, an OBJ result always counted as having lost all of them, so a correct GLB to OBJ conversion could fail with "materials 0%".
- A pass or a review now says what it can miss for these two files: a line right under the verdict in the report and in the short command-line answer; `scope` in `report.json`, `can_miss` in the short answer of `omnimetric gate` and of the MCP server. Verdicts, scores and exit codes do not depend on it.
- "Missing parts" names the parts in every report and answer, not only how many there are.
- The note about small holes first says what was found and why the result is a "review", then for which uses that matters. Before, it started with "Fine for most uses", which did not fit a "review". When a part differs clearly, only the fact is given, and the part with the largest difference is named.
- GLB: a part with several materials is several meshes in the file. With trimesh 5 these pieces were taken for separate parts, so a piece could be compared with a whole part: a file saved again without any change could show a "largest difference" of half a metre on a part, or a volume change of thousands of percent (verdicts by score were not affected, a verdict by tolerance could be). The pieces are now compared as one part.
- **The report ID is the same again when the same two files are checked twice.** Since 0.2.5 a running time was part of the result the ID is made from, so the ID could change from run to run. Reusing a converted STEP file changed it too. Both are now under `run` (`by_part_sec`, `cad_reused`). Verdicts and scores are not affected.
- `omnimetric-verify --help` and `omnimetric-mcp --help` print their help. Before, the first said "could not read" and the second started the server and waited without a word. Without the optional `mcp` package, `omnimetric-mcp` now says what to install.
- Parts placed by one array of positions (USD PointInstancer, GLB `EXT_mesh_gpu_instancing`) are read one by one, each at its place. Before, only the pattern part was read, once: a missing, moved, turned or hidden placement was not seen ("pass"), and the same model written out part by part failed. A `.gltf` with this extension has to be saved as GLB first. Files with such arrays take longer to check, because all their parts are now measured.
- USD: pictures of standard materials (UsdPreviewSurface with UsdUVTexture and its UVs) are read, so colors can be compared. A USD result with the right pictures no longer gets "color or texture lost", and a changed or lost picture is found when the original is USD. If a material of the result cannot be read (for example MDL only), the report says that colors were not compared.
- Less memory on models where thousands of thin triangles meet around one place: the candidates are measured in groups. The values are the same.
- Models with thousands of parts are checked faster (about a third less time in a test with 6,000 parts). The result is the same.
- OBJ and PLY files that have UVs but no picture (for example an OBJ sent without its material file) no longer get "color or texture lost". The reader puts in a small grey picture by itself, and that was taken for the original's texture.
- USD: `displayColor` written per triangle corner, per polygon or with indices is read as written. Before, only the first color of such a mesh was used, so the same colors written in another way gave a false "color differs" and a "review". When all materials of both USD files can be read, the material colors are compared, because a `displayColor` below a material is not seen. This also means that a changed material color is now found in USD files that have a `displayColor`.
- IFC: two parts that share the arcs of their sections (curved window frames) could be read with a wrong shape, so a correct result could look changed or get a too large maximum distance. Such parts are now read one by one.
- Without the optional support for STEP/IGES or IFC, the message names what to install (`pip install "pm-omnimetric[cad]"` or `[ifc]`). Before, it only said "CAD conversion failed" or named a missing module.
- Reports: a result with more faces than the original says "3.6% more" instead of "-3.6% fewer". `report.json` is unchanged (`tri_reduction_pct` is negative when there are more).
- Reports: the overall score on the first page is one line at the left ("90.16 / 100") on wide screens too.
- The note about the largest error no longer says "measured over the whole surface without gaps". It is the largest distance that was measured; the true maximum can be a little larger. The number is the same.
- Reports: the first picture shows the model standing upright, seen from above at an angle. Before, a table or a machine could lie on its side. Scores do not use this picture.
- The largest difference is right on models with thousands of long thin triangles. The fast search can give a much too large distance there, and only a fixed number of points was measured again, so a wrong large value could stay on top. Now the points are measured again until every point that could be the largest is exact.
- IFC files with map coordinates (hundreds of kilometres from the origin) are read without moving points by millimetres or centimetres.
- USD files: a missing part is named, as it already was for GLB. A missing part made of several separate shapes (a rack with posts and shelves) is counted as one part.
- GLB: parts that the shown scene does not use (leftovers of an editor) are no longer counted as parts of the model.
- The largest difference is also written on the first page of the report, below the verdict.
- The robot cell examples (and `--demo`) stand upright in GLB viewers. Their geometry is unchanged.
- README: the limits name the kinds of changes this version can miss. Reports: "part count" in the list of measured items is marked "for information", because a different number of parts alone does not change the verdict (only more than double or less than half gives a warning).

## 0.2.6 — missing parts and BIM properties are named (2026-12-24) · engine 2.9.9-rd34

The six bundled example cases give the same verdicts as in 0.2.5. Results can change for IFC originals and for results that lost hidden parts.

- A part that cannot be seen from outside and is missing in the result is now named, and the default preset says "review" (it said "pass" without a word). `simulation` already failed it; `visual` still passes but names the part.
- A large panel lost next to another panel a few millimetres away is now reported as missing, not as collapsed.
- IFC originals: openings (the empty volumes cut for doors and windows) are no longer counted as parts whose names were lost. A correct IFC to USD conversion of a house got an information score of 84 and a "review" because of this.
- IFC original against a USD result with BIM data (`ifc:psets:…`, `ifc:qtos:…`): every property value is now really compared, whatever the language of the property name. Before, they were skipped. If all property sets are lost, the information score drops.
- BIM elements that are not in the result are named (matched by GlobalId). If the result format holds no BIM properties at all, the report says how many were not compared; the score does not count them.
- Reports: when a part is missing, the score line now says that the missing part is not in the score, and a result that is not a pass no longer rounds up to 100.00. A small change in the face count is shown as a number ("40 fewer faces") instead of "no change".
- Reports: when the changed part is hidden behind walls (a room, a building, a housing), the pictures leave out the surfaces in front of it, so the part can be seen. Before, they showed only the outside wall.
- UVs: a part that the converter split into pieces, one per material, is counted as one part. Before, its UVs were reported as lost although they were there (a 555-part model got an information score of 94.8 instead of 99.98). A real UV loss is still found.
- `omnimetric gate` passes on the reason when a pair cannot be measured (for example a compressed GLB without the decoder).

## 0.2.5 — tolerance check in assemblies fixed (2026-12-24) · engine 2.9.9-rd33

The six bundled example cases give the same verdicts as in 0.2.3. Scores can rise slightly on assemblies. 0.2.4 was not released on its own; its changes are included here.

- **Tolerance check in assemblies (please re-check results close to your tolerance).** The largest difference used the nearest surface of the whole model. When a neighbouring part sat very close, such as a bolt inside a hole, that neighbour could hide part of the change: a hole reduced from 23 to 19 mm (2.0 mm per side) around a 20 mm bolt was reported as 1.5 mm and passed a 1.8 mm tolerance. Every part is now also measured against the same part in the other file, with the same two independent methods, and the larger value is used for the tolerance verdict and the reported maximum. It needs part names that match in both files; without them the earlier whole-model value is used. Scores do not change. New JSON field: `by_part`. New note `PART_MAX` names the part with the largest difference. The check takes longer on large assemblies.
- USD per-corner (faceVarying) normals are read as written instead of being averaged at the shared point. Flat-shaded walls and boxes no longer get a false "shading" note. Where two faces touch back to back, shading is compared with the face that points the same way.
- Largest error relative to part size: a deviation on a large part is no longer divided by the size of a small part touching it. A result point is matched to its own part (same name, otherwise the original part most of its body lies on). The check from original to result is unchanged, so damaged small parts are still caught.

## 0.2.4 — not released separately, included in 0.2.5 · engine 2.9.9-rd31

Verdicts and scores are the same as in 0.2.3.

- `omnimetric gate` (also used by the hosted MCP on Hugging Face) now names the missing and badly changed parts, says what each finding code means, and gives the next step. New fields: `missing_parts`, `missing_count`, `badly_changed_parts`, `badly_changed_count`, `next_step`, and `meaning` in each of `top_issues`. The earlier fields are unchanged.
- The local MCP answer (`omnimetric_check`) also has `meaning` for each flag and `next_step`.

## 0.2.3.post1 — install fix for new Python (2026-12-21) · engine 2.9.9-rd31

Packaging only; results are the same as 0.2.3.

- `uvx`/`uv` on a computer without a suitable Python picked Python 3.15, where open3d has no wheel yet, so the install failed. The package now declares Python 3.10–3.14. The install lines (README, `omnimetric mcp-config`, `--selftest` hints, MCP registry entry) now pass `--python 3.12` to uvx, because uvx picks its Python before it reads the package's Python range.

## 0.2.3 — IFC vs USD/GLB, USD normals, OBJ names, clearer AI tool description (2026-12-21) · engine 2.9.9-rd31

The six bundled example cases give the same verdicts and scores as in 0.2.2. Results can change for the pairs listed below.

- IFC original vs USD or GLB result: the IFC is turned Y-up like the converted file, and IfcSpace (room volumes) and openings are left out, so a correct conversion is no longer failed for an axis or room mismatch. Parts split by material are compared as one part.
- USD results: vertex normals are read, so a USD result that has normals no longer gets a false "normals lost" note. If USD support is not installed, the message says how to add it.
- OBJ without materials: part names from `o`/`g` lines are kept, so the name retention score is no longer 0%.
- Originals with flat (faceted) normals no longer get a "normals lost" note when the result keeps them flat.
- MCP: `serverInfo.version` is the package version; the tool description now says when to use it (after converting, reducing or AI-editing a 3D file) and the server tells the agent to treat it as an exit gate. `SKILL.md` is at the repository top.

## 0.2.2 — gate command and GitHub Action (2026-12-20) · engine 2.9.9-rd31

Verdicts, scores and report fingerprints are the same as in 0.2.1.

- `omnimetric gate ORIGINAL CONVERTED`: the agent and CI gate is now a built-in command (short verdict JSON, exit 0 only on pass, `--allow-review`, `--json-out`, `--preset`, `--unit`, `--tol-mm`). `examples/agent/gate.py` now calls it.
- GitHub Action (`action.yml`): `uses: pocketmemory-ai/pm-omnimetric@v0.2.2` with `original` and `converted`; outputs `verdict` and `score`, writes the job summary and keeps the report as an artifact.
- The verdict JSON now carries the package version in `version`.

## 0.2.1 — STEP and English output fixes, report pictures, agent gate example (2026-12-20) · engine 2.9.9-rd31

Verdicts, scores and report fingerprints for GLB, glTF, OBJ, STL and PLY pairs are the same as in 0.2.0 (20 fixed cases checked). STEP pairs can change, as listed below.

- STEP and IGES: each part is read as one mesh, so a part is no longer split into pieces (one missing bolt is one missing part, not three).
- A renamed top assembly (for example `jig` to `jig2`) is compared as the same assembly; renaming it alone no longer lowers the structure score.
- `--unit` on the command line no longer rescales STEP, IGES or IFC files (they carry their own unit; distances were 1000 times too small with `--unit mm`). The report says the unit was not used.
- English runs also write `report_en.json`: verdict, levels and flag sentences in English. `report.json` is unchanged and stays the file `omnimetric-verify` checks.
- Report: when pieces of one part are grouped, the missing-part sentence counts parts by name (ko, en, ja), as the MCP answer does.
- Report: problem-area close-ups now appear (they were never drawn in the public versions; a picture setting was missing).
- Report: the "Original vs result" picture uses the view where the change shows most, instead of always the first view.
- Report: a review or fail report ends with one line and a link to PM AutoTwin Studio, for fixing the file or checking customer-scale files. Not shown on pass; `report.json` unchanged.
- For AI agents and CI: `examples/agent/gate.py` compares two files, prints a short verdict JSON (`schema/verdict.schema.json`) and exits 0 on pass, 1 on review or fail, 2 when the pair could not be measured.
- Issue form "Result looks wrong" (false alarm, missed problem, wrong number, or confirmed by an engineer).
- Every push now re-checks the six example pairs on Windows, Linux and macOS (verdict, score and flags must match `tests/expected_examples.json`).

## 0.2.0 — judge by your tolerance, opt-in (2026-12-17) · engine 2.9.9-rd31 (unchanged)

Without the new option, verdicts, scores and report fingerprints are the same as in 0.1.3.

- `--judge-by-tol` (with `--tol-mm`), MCP `judge="tolerance"`, `omnimetric batch --judge-by-tol`: when no critical flag is found and every point is within your tolerance (the upper bound included), the verdict is **Pass (by your tolerance)**. The report shows the tag, the rule and the verdict the score alone would give. If any condition is not met, the usual rule applies and the report says why ("tolerance rule not applied").
- Off by default. A missing part or a distance over your tolerance still fails.
- Report header: "Version: Package 0.2.0 · Engine 2.9.9", so the pip version and the engine version are told apart.
- Report summary: under the default reference limit (no tolerance of yours), one line says it is a reference, not a pass/fail line: a part above it is noted as Info, and review starts at about 2.4% of part size.
- MCP `omnimetric_check` answer: a one-sentence `summary` first (verdict, missing parts by name, critical causes, largest distance against your tolerance, and why `judge="tolerance"` was not used when it was asked); `top_deviations` (the 3 largest distances with position, the same points as the report heat map); the `MISSING` flag line counts parts by name, not STEP pieces; a hint when part names are kept but parent-child links are lost (usually a renamed assembly).
- MCP and `omnimetric batch`: `unit=` is ignored for STEP and IGES pairs (they carry their own unit; giving one made distances 1000 times too small).

## 0.1.3 — check a folder (2026-12-17) · engine 2.9.9-rd31 (unchanged)

Verdicts, scores and report fingerprints are the same as in 0.1.2.

- `omnimetric batch ORIGINALS RESULTS` and the MCP tool `omnimetric_check_folder`: pair each result with its original by name, check them one by one with progress, and write a one-page summary (`batch_summary.html`, `.md`, `.json`) with pass / review / fail counts, why, the next step and links to each report. Files without a pair are listed as "no pair".
- MCP `omnimetric_check`: with `tol_mm`, the answer now has `tolerance` (largest distance, share within, and a note when all points are within your tolerance but the verdict is still review or fail).
- Pieces of one part (STEP exports such as `screw_4_6`, `screw_4_8`, `screw_4_9`) are listed once, as `screw_4 (3 pieces)`, in the MCP answer and the `--brief` line. The report itself is unchanged.
- `omnimetric --demo`: try it with no files. Two checks on the robot work cell that now ships with the package: the cell made lighter in PM AutoTwin Studio (reduction 50%) passes, the same cell with one screw removed on purpose fails and the screw is named. The package grows by about 5 MB.
- New example `examples/real/cell_studio_50pct.glb` (see `NOTICE.md`), first in the README and on the web page.
- README: what decides the verdict (automatic, from the score and flags; `--tol-mm` never turns review or fail into pass), a large BIM example, a "Checked by PM OmniMetric" badge for your own README, Discussions. Issue forms have an optional "Company / use" field.

## 0.1.2 — MCP setup without paths (2026-12-16) · engine 2.9.9-rd31 (unchanged)

Verdicts, scores and report fingerprints are the same as in 0.1.1; only the MCP setup changed.

- One setting with no path in it, for anyone with uv: `{"command": "uvx", "args": ["--from", "pm-omnimetric[mcp]", "omnimetric-mcp"]}` (README).
- `omnimetric mcp-config [claude-desktop|cursor|vscode|claude-code]` prints a ready-to-paste setting with the full path of your installation, and where the app keeps its settings file (for Claude Code: the `claude mcp add` line). It does not change any file.
- `omnimetric-mcp --selftest` starts the server the way an AI app does, lists the tools, checks a small example pair that now ships with the package, and ends with "OK, ready to connect".

## 0.1.1 — clearer messages (2026-12-16) · engine 2.9.9-rd31 (unchanged)

Verdicts, scores and report fingerprints are the same as in 0.1.0; only messages and report wording changed.

- Wrong unit: when the unit you chose with `--unit` gives an implausible size (for example a model made in millimetres read as metres, or a metre model read as millimetres), the report, the `--brief` line, the JSON output (`unit_check`) and the MCP `unit_hint` now say so and suggest the likely unit.
- Truncated or damaged GLB/OBJ/STL/PLY files: a plain message ("This file could not be read to the end — it may be truncated or damaged") instead of the parser's error. The parser's message stays in `error.json` (`detail`); `error.json` also gets `reason: file_unreadable` and the file name.
- Report header: "Self-check — not an issued report" instead of "Self-check (no report number)".
- Report footer: links to the source code (GitHub) and to contact (www.pmautotwin.com).
- Several places found: `--brief` now lists up to 8 (was 3), says how many places were found, counts pieces of one part at one place once, and numbers parts that share a name (`#1`, `#2`) next to their position. MCP and the browser demo do the same.
- Files possibly swapped: when the result has more parts than the original, shapes were added and nothing is missing, the report, `--brief` (`order:`), the MCP tool (`order_hint`) and the browser demo ask whether the two files were given in the wrong order.
- Reports made by a web page (environment variable `OMNIMETRIC_CONTEXT=web`, used by the Hugging Face Space) explain how to judge against your own tolerance without naming the command-line option `--tol-mm`.

## 0.1.0 — first public release (2026-12-16) · engine 2.9.9-rd31

- `omnimetric original converted --out result`: compares a converted or optimized 3D model with its original and writes a report (HTML in English, Korean or Japanese, plus `report.json`) with a verdict — Pass, Review or Fail — and the reasons for it.
- Inputs: GLB/glTF, OBJ, STL, PLY; with extras also USD (`[usd]`), IFC (`[ifc]`) and STEP/CAD (`[cad]`).
- Names a missing part — or a part that is still there but whose shape changed badly — with its size and where it is in the model.
- Notices when the sizes look like millimetres read as metres and says how to rerun (`--unit mm`).
- Purpose presets (`--preset general | simulation | visual`).
- For scripts and CI: `--brief` (one line) and `--fail-on fail|review` (exit code 1).
- `omnimetric-verify` checks that a report was not edited and, with the input files, that it can be reproduced.
- `omnimetric-compare` puts several results of the same original side by side.
- MCP server `omnimetric-mcp` for AI tools.
