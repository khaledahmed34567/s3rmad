#!/usr/bin/env python3
"""Build-time patch for the staged public/learn.html.

Applies exact, counted string replacements to a copy of learn.html. The repo's
learn.html is never touched. Any pattern that does not appear exactly once
aborts the build, so a shifted file fails loudly instead of shipping half a patch.

The script is idempotent: running it twice over the same file is a no-op, which
matters because the workflow calls it more than once in a run.

Patch set (2026-12-06):
  1. every lesson stays locked until the lesson before it is done
  2. progress keeps the per-lesson done map, not just a count
  3. the first unfinished lesson drives «كمّل من هنا» and the resume card
  4. a subscribe action on every course card
"""
import io
import sys

APPLIED = []


def sub(s, old, new, label, marker=None):
    """Replace one exact block.

    Idempotent two ways: a marker that is already present means an additive
    patch ran before, and a replaced block leaves the old text gone with the
    new text in its place.
    """
    if marker is not None and marker in s:
        return s
    if old not in s and new in s:
        return s
    n = s.count(old)
    if n != 1:
        raise SystemExit("learn-patch: %s matched %d times, expected exactly 1" % (label, n))
    APPLIED.append(label)
    return s.replace(old, new)


path = sys.argv[1] if len(sys.argv) > 1 else "public/learn.html"
s = io.open(path, encoding="utf-8").read()
before = len(s.encode("utf-8"))

# 1. lock rule: previous lesson done, no quiz exception
s = sub(
    s,
    'function seqLocked(cid, l){ var ls = lvLessons(cid), i = ls.indexOf(l); if (i <= 0) return false; var pv = ls[i - 1]; return hasQuiz(pv) && !lp(cid, pv.id).done; }',
    'function seqLocked(cid, l){ var ls = lvLessons(cid), i = ls.indexOf(l); if (i <= 0) return false; var pv = ls[i - 1]; return !lp(cid, pv.id).done; }',
    "seqLocked",
)

# 2a. keep the done map alongside the count
s = sub(
    s,
    'var enr = {}, prog = {}, orders = [], certs = [], labs = [], myLabs = {}, tasks = [], myTasks = {};',
    'var enr = {}, prog = {}, progDone = {}, orders = [], certs = [], labs = [], myLabs = {}, tasks = [], myTasks = {};',
    "progDone declaration",
)
s = sub(
    s,
    'if (r[2]) r[2].forEach(function(x){ var ls = (x.data().lessons)||{}; var n = 0; Object.keys(ls).forEach(function(k){ if (ls[k] && ls[k].done) n++; }); prog[x.id] = n; });',
    'if (r[2]) r[2].forEach(function(x){ var ls = (x.data().lessons)||{}; var n = 0; Object.keys(ls).forEach(function(k){ if (ls[k] && ls[k].done) n++; }); prog[x.id] = n; progDone[x.id] = ls; });',
    "progDone fill",
)
# 2b. expose it on DATA
s = sub(
    s,
    'DATA = { d:d, enr:enr, prog:prog, orders:orders,',
    'DATA = { d:d, enr:enr, prog:prog, progDone:progDone, orders:orders,',
    "DATA.progDone",
)

# 3. first unfinished lesson, with the old count-based pick as the fallback for
#    a finished course
s = sub(
    s,
    'function lessonHref(cid){ var ls = courseLessons(cid), n = (DATA && DATA.prog && DATA.prog[cid]) || 0, l = ls[Math.min(n, ls.length - 1)] || ls[0]; return l ? "/learn#learn-" + cid + "-" + l.id : "/learn#course-" + cid; }',
    'function firstOpen(cid){ var ls = courseLessons(cid), dn = (DATA && DATA.progDone && DATA.progDone[cid]) || {}; for (var i = 0; i < ls.length; i++){ if (!(dn[ls[i].id] && dn[ls[i].id].done)) return ls[i]; } return null; }\n'
    '  function lessonHref(cid){ var ls = courseLessons(cid), dn = (DATA && DATA.progDone && DATA.progDone[cid]) || {}, l = null; for (var i = 0; i < ls.length; i++){ if (!(dn[ls[i].id] && dn[ls[i].id].done)){ l = ls[i]; break; } } if (!l) l = ls[Math.min((DATA && DATA.prog && DATA.prog[cid]) || 0, ls.length - 1)] || ls[0]; return l ? "/learn#learn-" + cid + "-" + l.id : "/learn#course-" + cid; }',
    "lessonHref",
)

# 3b. the resume card and the «كمّل من هنا» card name the same lesson
s = sub(
    s,
    'var ls0 = courseLessons(id), nx0 = ls0[D.prog[id] || 0];',
    'var ls0 = courseLessons(id), nx0 = firstOpen(id) || ls0[D.prog[id] || 0];',
    "resume card next lesson",
)
s = sub(
    s,
    'var ls = courseLessons(id), nx = ls[D.prog[id] || 0];',
    'var ls = courseLessons(id), nx = firstOpen(id) || ls[D.prog[id] || 0];',
    "continue card next lesson",
)

# 4. a subscribe action on every course card: free courses open the course,
#    paid courses go through the existing order and receipt flow
s = sub(
    s,
    'var dt = el("button","btn done", esc(t("cmDetails"))); dt.type = "button";\n      dt.style.marginInlineEnd = "8px";\n      dt.addEventListener("click", function(){ openCourse(id); });\n      row.appendChild(dt);',
    'var dt = el("button","btn done", esc(t("cmDetails"))); dt.type = "button";\n      dt.style.marginInlineEnd = "8px";\n      dt.addEventListener("click", function(){ openCourse(id); });\n      row.appendChild(dt);\n'
    '      if (!mine && c.status !== "soon"){\n'
    '        var sb = el("button", "btn done", esc(Number(c.price) > 0 ? tt("اشترك الآن", "Subscribe") : tt("سجّلني في الكورس", "Enroll"))); sb.type = "button";\n'
    '        if (Number(c.price) > 0){ sb.setAttribute("data-pl", "course"); sb.setAttribute("data-c", id); }\n'
    '        else { sb.addEventListener("click", function(){ openCourse(id); }); }\n'
    '        row.appendChild(sb);\n'
    '      }',
    "course card subscribe",
    marker='sb.setAttribute("data-pl", "course")',
)


# 5. a track-level subscribe button. A track is not purchasable on its own, so
#    the button opens the Plans view and the tooltip says one plan covers the track.
s = sub(
    s,
    '      var st2 = el("a", nxt ? "pact" : "pact done", esc(nxt ? t("trackStart") : t("trackReview")));\n      st2.href = lessonHref(nxt || tr.courses[0]);\n      acts.appendChild(st2);',
    '      var st2 = el("a", nxt ? "pact" : "pact done", esc(nxt ? t("trackStart") : t("trackReview")));\n      st2.href = lessonHref(nxt || tr.courses[0]);\n      acts.appendChild(st2);\n'
    '      if (joined < tr.courses.length){\n'
    '        var tsub = el("button", "pact", esc(tt("اشترك في المسار", "Subscribe to this track"))); tsub.type = "button";\n'
    '        tsub.setAttribute("data-v2", "plans");\n'
    '        tsub.title = tt("الباقة الواحدة تفتح كل كورسات المسار", "One plan opens every course in this track");\n'
    '        acts.appendChild(tsub);\n'
    '      }',
    "track subscribe",
    marker='tsub.setAttribute("data-v2", "plans")',
)

io.open(path, "w", encoding="utf-8").write(s)
after = len(s.encode("utf-8"))
print("learn-patch: applied %d replacements, %d -> %d bytes" % (len(APPLIED), before, after))
