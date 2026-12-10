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
  7. rename the course card row's local `tt` so patch 4's tt() call reaches the translator
  8. a failed catalog read shows an error row with Retry, never the built-in course table
  9. the Student details overlay is rebuilt when the language changes
  10. a loading row in the catalog list while the courses read is pending
  11. a refused certificate says why, per reason, in Arabic and English (gate:exam,
      gate:project, gate:examsig, gate:projsig), survives a reload, repaints when the card
      re-renders, and the certificate view and the request toast stop claiming issuance
  12. every other refusal code gets an honest sentence: quiz under the pass mark, a lesson or
      step not finished, a name the certificate will not take, a course not issued
      automatically, and the codes that are our fault; the eligibility card stops promising
      automatic issuance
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
#    paid courses go through the existing order and receipt flow. The free button writes
#    users/{uid}/enroll/{id} (same doc the lesson player's Enroll writes), once, then re-renders.
s = sub(
    s,
    'var dt = el("button","btn done", esc(t("cmDetails"))); dt.type = "button";\n      dt.style.marginInlineEnd = "8px";\n      dt.addEventListener("click", function(){ openCourse(id); });\n      row.appendChild(dt);',
    'var dt = el("button","btn done", esc(t("cmDetails"))); dt.type = "button";\n      dt.style.marginInlineEnd = "8px";\n      dt.addEventListener("click", function(){ openCourse(id); });\n      row.appendChild(dt);\n'
    '      if (!mine && c.status !== "soon"){\n'
    '        var sb = el("button", "btn done", esc(Number(c.price) > 0 ? tt("اشترك الآن", "Subscribe") : tt("سجّلني في الكورس", "Enroll"))); sb.type = "button";\n'
    '        if (Number(c.price) > 0){ sb.setAttribute("data-pl", "course"); sb.setAttribute("data-c", id); }\n'
    '        else { sb.addEventListener("click", function(){\n'
    '          if (DATA && DATA.enr && DATA.enr[id]){ openCourse(id); return; }\n'
    '          sb.disabled = true;\n'
    '          firebase.firestore(learnApp).collection("users").doc(uid).collection("enroll").doc(id).set({ at: firebase.firestore.FieldValue.serverTimestamp() }).then(function(){\n'
    '            if (DATA){ DATA.enr[id] = 1; if (DATA.ids.indexOf(id) < 0) DATA.ids.push(id); }\n'
    '            lvToast(tt("تم تسجيلك في الكورس", "You are enrolled")); render();\n'
    '          }).catch(function(){ sb.disabled = false; lvToast(tt("تعذر التسجيل الآن", "Could not enroll now")); });\n'
    '        }); }\n'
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

# 6. lab gate: the page's own «إتمام المهمة» is disabled until the pass lands, so when the gate
#    inserts its enabled one the learner sees two side by side. Hide the page's own while the
#    gate owns the step, and tag the gate's own button so a re-render never doubles it.
s = sub(
    s,
    '''    var btn = step ? step.querySelector('button[data-lv="done"]') : null;
    var tag = step ? step.querySelector(".lv-tag") : null;''',
    '''    var pbtn = step ? step.querySelector('button[data-lv="done"]:not([data-lgs-own])') : null;
    var own = step ? step.querySelector('button[data-lgs-own="1"]') : null;
    var tag = step ? step.querySelector(".lv-tag") : null;''',
    "labgate page button lookup",
    marker="var pbtn = step ? step.querySelector",
)
s = sub(
    s,
    '''    if (!ok){
      if (btn && btn.parentNode) btn.parentNode.removeChild(btn);
      if (tag && tag.parentNode) tag.parentNode.removeChild(tag);
      var chk2 = box.querySelector('[data-lgs="check"]'); if (chk2) chk2.hidden = false;
    } else if (since(labId)){
      var chk3 = box.querySelector('[data-lgs="check"]'); if (chk3) chk3.hidden = true;
    } else {
      if (tag && tag.parentNode) tag.parentNode.removeChild(tag);
      if (!btn){
        var nb = document.createElement("button");
        nb.className = "lv-btn acc"; nb.setAttribute("data-lv", "done");
        nb.textContent = "✓ " + T("إتمام المهمة", "Complete task");
        nb.addEventListener("click", function(){ markSince(labId); }, true);
        box.parentNode.insertBefore(nb, box.nextSibling);
      }
      var chk = box.querySelector('[data-lgs="check"]'); if (chk) chk.hidden = true;
    }''',
    '''    if (!ok){
      if (pbtn && pbtn.parentNode) pbtn.parentNode.removeChild(pbtn);
      if (own && own.parentNode) own.parentNode.removeChild(own);
      if (tag && tag.parentNode) tag.parentNode.removeChild(tag);
      var chk2 = box.querySelector('[data-lgs="check"]'); if (chk2) chk2.hidden = false;
    } else if (since(labId)){
      if (own && own.parentNode) own.parentNode.removeChild(own);
      var chk3 = box.querySelector('[data-lgs="check"]'); if (chk3) chk3.hidden = true;
    } else {
      if (tag && tag.parentNode) tag.parentNode.removeChild(tag);
      /* the page's own done button is disabled until the pass lands: hide it while the gate
         owns the step so the learner does not see two «إتمام المهمة» buttons */
      if (pbtn){ pbtn.hidden = true; pbtn.disabled = true; if (pbtn.style) pbtn.style.display = "none"; }
      if (!own){
        var nb = document.createElement("button");
        nb.className = "lv-btn acc"; nb.setAttribute("data-lv", "done"); nb.setAttribute("data-lgs-own", "1");
        nb.textContent = "✓ " + T("إتمام المهمة", "Complete task");
        nb.addEventListener("click", function(){ markSince(labId); }, true);
        box.parentNode.insertBefore(nb, box.nextSibling);
      }
      var chk = box.querySelector('[data-lgs="check"]'); if (chk) chk.hidden = true;
    }''',
    "labgate single done button",
    marker='data-lgs-own", "1"',
)

# 7. offline bar: navigator.onLine is not a real signal (a fresh browser session can report it
#    false while every write is going through). Show the bar only after a Firebase or Worker
#    request actually fails, and clear it on the next successful one.
s = sub(
    s,
    '    var off=navigator.onLine===false,ar=(document.documentElement.lang||"ar").indexOf("ar")==0;',
    '    var off=window.__SL_NETFAIL===true,ar=(document.documentElement.lang||"ar").indexOf("ar")==0;',
    "offline bar flag",
    marker="var off=window.__SL_NETFAIL===true",
)
s = sub(
    s,
    'window.addEventListener("offline",upd);window.addEventListener("online",upd);',
    '''if(!window.__SL_NETFAIL_WATCH){window.__SL_NETFAIL_WATCH=1;
  try{ var of=window.fetch;
    if(typeof of==="function"){ window.fetch=function(input,init){
      var u=typeof input==="string"?input:String((input&&input.url)||"");
      var p=of.apply(this,arguments);
      if(!p||!p.then||!/googleapis\\.com|workers\\.dev|firebaseio\\.com/.test(u))return p;
      return p.then(function(r){ if(window.__SL_NETFAIL===true){window.__SL_NETFAIL=false;upd();} return r; },
                    function(e){ window.__SL_NETFAIL=true;upd();throw e; });
    }; }
  }catch(e){}
}
window.addEventListener("offline",function(){upd();});window.addEventListener("online",function(){window.__SL_NETFAIL=false;upd();});''',
    "offline bar watch",
    marker="__SL_NETFAIL_WATCH",
)

# 7. the course card row builder declares a local `var tt` (the text box div). Patch 4 calls the
#    page translator tt(ar, en) inside that same callback, and the hoisted local shadows it, so the
#    first card throws "tt is not a function" and the catalog renders nothing. Rename the local.
s = sub(
    s,
    '      var tt = el("div","tt");\n      tt.appendChild(el("b", null, esc(lang === "ar" ? c.ar : c.en)));\n      var chips = \'<span class="chip2\' + (c.level !== "beginner" ? " gold" : "") + \'">\' + esc(t(c.level !== "beginner" ? "inter" : "beginner")) + \'</span>\'\n        + \'<span class="chip2 grey">\' + c.hours + " " + esc(t("hoursU")) + \'</span>\'\n        + (function(){ var L2 = courseLessons(id).length; return L2 ? \'<span class="chip2 grey">\' + L2 + " " + esc(t("lessonsAll")) + \'</span>\' : \'\'; })()\n        + (c.status === "soon" ? \'<span class="chip2 grey">\' + esc(t("soon")) + \'</span>\' : \'\')\n        + (mine ? \'<span class="chip2">\' + esc(t("joinedB")) + (n ? " · " + n + " " + esc(t("lessonsDone")) : "") + \'</span>\' : \'\');\n      tt.appendChild(el("span", null, chips));\n      tt.appendChild(el("span", null, \'<b style="font-weight:500;color:\' + (payPrice(id) ? "var(--ink)" : "var(--green)") + \'">\' + esc(payPrice(id) ? (payPrice(id) + " " + (lang === "ar" ? "ج.م" : "EGP")) : t("free")) + \'</b>\'));\n      row.appendChild(tt);',
    '      var tbox = el("div","tt");\n      tbox.appendChild(el("b", null, esc(lang === "ar" ? c.ar : c.en)));\n      var chips = \'<span class="chip2\' + (c.level !== "beginner" ? " gold" : "") + \'">\' + esc(t(c.level !== "beginner" ? "inter" : "beginner")) + \'</span>\'\n        + \'<span class="chip2 grey">\' + c.hours + " " + esc(t("hoursU")) + \'</span>\'\n        + (function(){ var L2 = courseLessons(id).length; return L2 ? \'<span class="chip2 grey">\' + L2 + " " + esc(t("lessonsAll")) + \'</span>\' : \'\'; })()\n        + (c.status === "soon" ? \'<span class="chip2 grey">\' + esc(t("soon")) + \'</span>\' : \'\')\n        + (mine ? \'<span class="chip2">\' + esc(t("joinedB")) + (n ? " · " + n + " " + esc(t("lessonsDone")) : "") + \'</span>\' : \'\');\n      tbox.appendChild(el("span", null, chips));\n      tbox.appendChild(el("span", null, \'<b style="font-weight:500;color:\' + (payPrice(id) ? "var(--ink)" : "var(--green)") + \'">\' + esc(payPrice(id) ? (payPrice(id) + " " + (lang === "ar" ? "ج.م" : "EGP")) : t("free")) + \'</b>\'));\n      row.appendChild(tbox);',
    "course card text box rename",
    marker='var tbox = el("div","tt");\n      tbox.appendChild(el("b", null, esc(lang === "ar" ? c.ar : c.en)));',
)

# 8. a failed catalog read must not paint the built-in table. loadCatalog swallowed read errors into an
#    empty result, so applyCatalog kept every built-in course and the promise pinned that for the page's
#    life. Retry the reads, and on a final failure show nothing plus an error row with a Retry button.
s = sub(
    s,
    '  function loadCatalog(){\n    if (CATALOG_P) return CATALOG_P;\n    var fs = firebase.firestore(learnApp);\n    CATALOG_P = Promise.all([\n      fs.collection("content_courses").get().catch(function(){ return null; }),\n      fs.collection("content_tracks").get().catch(function(){ return null; })\n    ]).then(function(r){\n      var rc = [], rt = [];\n      if (r[0]) r[0].forEach(function(d){ rc.push(Object.assign({ id: d.id }, d.data())); });\n      if (r[1]) r[1].forEach(function(d){ rt.push(Object.assign({ id: d.id }, d.data())); });\n      applyCatalog(rc, rt);\n    }).catch(function(){});\n    return CATALOG_P;\n',
    '  var CATALOG_FAIL = false;\n  function readCatRetry(name, n){\n    return firebase.firestore(learnApp).collection(name).get().catch(function(e){\n      if (n >= 3) throw e;\n      return new Promise(function(ok){ setTimeout(ok, n * 800); }).then(function(){ return readCatRetry(name, n + 1); });\n    });\n  }\n  function loadCatalog(){\n    if (CATALOG_P) return CATALOG_P;\n    CATALOG_FAIL = false;\n    CATALOG_P = Promise.all([\n      readCatRetry("content_courses", 1),\n      readCatRetry("content_tracks", 1)\n    ]).then(function(r){\n      var rc = [], rt = [];\n      r[0].forEach(function(d){ rc.push(Object.assign({ id: d.id }, d.data())); });\n      r[1].forEach(function(d){ rt.push(Object.assign({ id: d.id }, d.data())); });\n      applyCatalog(rc, rt);\n    }).catch(function(){\n      /* never fall back to the built-in table: that would paint courses and prices nobody published */\n      CATALOG_FAIL = true; CATALOG_P = null;\n      COURSES = {}; CDET = {}; TRACKS = [];\n      try { applySubEnr(); } catch(e){}\n    });\n    return CATALOG_P;\n',
    "catalog load: retry, no built-in fallback",
    marker="function readCatRetry(name, n){",
)
s = sub(
    s,
    '    if (!cids.length){ cl2.appendChild(el("div","empty", esc(CATF === "fav" ? t("favNone") : t("catNone")))); }\n',
    '    if (CATALOG_FAIL){\n      var cfr = el("div","empty", esc(lang === "ar" ? "تعذر تحميل الدورات. اتأكد من الاتصال وحاول تاني." : "Could not load the courses. Check your connection and try again.") + "<br>");\n      var cfb = el("button","fchip", esc(lang === "ar" ? "إعادة المحاولة" : "Retry")); cfb.type = "button";\n      cfb.addEventListener("click", function(){ cfb.disabled = true; CATALOG_P = null; loadCatalog().then(function(){ render(); }); });\n      cfr.appendChild(cfb); cl2.appendChild(cfr);\n    } else if (!cids.length){ cl2.appendChild(el("div","empty", esc(CATF === "fav" ? t("favNone") : t("catNone")))); }\n',
    "catalog failure row with retry",
    marker="var cfr = el(\"div\",\"empty\"",
)

# 9. the Student details overlay is built once, so a language switch left it in the old language.
#    Remember the gate's arguments, and on applyLang rebuild it in the new language, keeping typed values.
s = sub(
    s,
    "  function profileGate(u, d, existed){\n    if (!u) return;\n",
    "  var STU_ARGS = null;\n"
    "  function stuRebuild(){\n"
    "    var old = $(\"stuGate\"); if (!old || !STU_ARGS) return;\n"
    "    var f = old.querySelector(\"form\"), vals = {};\n"
    "    if (f) Array.prototype.forEach.call(f.elements, function(x){ if (x.name) vals[x.name] = x.value; });\n"
    "    old.remove();\n"
    "    profileGate(STU_ARGS[0], STU_ARGS[1], STU_ARGS[2]);\n"
    "    var nf = $(\"stuForm\"); if (!nf) return;\n"
    "    Object.keys(vals).forEach(function(k){ var x = nf.elements[k]; if (x && vals[k]) x.value = vals[k]; });\n"
    "  }\n"
    "  function profileGate(u, d, existed){\n    if (!u) return;\n    STU_ARGS = [u, d, existed];\n",
    "student form: remember args, add rebuild",
    marker="function stuRebuild(){",
)
s = sub(
    s,
    '    if (DATA) render(); try { if (typeof renderLesson === "function"',
    '    try { stuRebuild(); } catch(e){}\n    if (DATA) render(); try { if (typeof renderLesson === "function"',
    "student form: rebuild on language change",
    marker="try { stuRebuild(); } catch(e){}",
)

# 10. the catalog list is empty until the courses read settles. Say so instead of showing a blank list.
s = sub(
    s,
    "    return loadCatalog().then(function(){ return loadInner(u); });\n",
    "    try { var cl0 = $(\"catList\"); if (cl0 && !cl0.firstChild) cl0.appendChild(el(\"div\",\"empty\", esc(lang === \"ar\" ? \"جارٍ تحميل الدورات...\" : \"Loading courses...\"))); } catch(e){}\n"
    "    return loadCatalog().then(function(){ return loadInner(u); });\n",
    "catalog loading row",
    marker="Loading courses...",
)


# 11. a refused automatic certificate now says why. The worker answers /receipt kind "cert"
#     with auto:false and why gate:exam, gate:project, gate:examsig or gate:projsig when it
#     will not issue the certificate. The block that read that reply only recognised it when
#     the reply also carried auto:false, and two of the four reasons shared one vague line.
#     Each reason now gets its own plain sentence: what is missing, and what to do next.
s = sub(
    s,
    "function msg(why){\n why=String(why||'');\n if(why==='gate:exam')return T2('لازم تنجح في الامتحان النهائي الأول، وبعدها اطلب الشهادة تاني.','You need to pass the final exam first. Then request your certificate again.');\n if(why==='gate:project')return T2('لازم تجتاز مراجعة المشروع الأول، وبعدها اطلب الشهادة تاني.','Your project needs a passing review first. Then request your certificate again.');\n if(why==='gate:examsig'||why==='gate:projsig')return T2('مقدرناش نتأكد من نتيجتك. لو نجحت جرّب تاني، ولو لسه لازم تنجح الأول.','We could not verify your result. If you have passed, try again; if not, pass it first.');\n return T2('مقدرناش نتأكد من نتيجتك دلوقتي. جرّب تاني بعد شوية.','We could not verify your result right now. Try again in a moment.')}",
    "function msg(why){\n why=String(why||'');\n if(why==='gate:exam')return T2('شهادتك محتاجة إنك تنجح في الامتحان النهائي للكورس. افتح الكورس وخلّص الامتحان، وبعدها ارجع هنا واضغط «جرّب تاني».','Your certificate needs a pass in the course final exam. Open the course, finish the exam, then come back here and tap \"Try again\".');\n if(why==='gate:project')return T2('شهادتك محتاجة إن المشروع بتاعك يتسلّم ويعدّي المراجعة. افتح الكورس وخلّص خطوة المشروع، وبعد ما يتقبل ارجع هنا واضغط «جرّب تاني».','Your certificate needs your project handed in and passed in review. Open the course, finish the project step, and once it is accepted come back here and tap \"Try again\".');\n if(why==='gate:examsig')return T2('نتيجة الامتحان اللي عندنا مش مطابقة، فمش بنقدر نصدر الشهادة عليها. دخّل الامتحان تاني، ولو حصل نفس الحاجة كلم الدعم من حسابك.','The exam result we have does not check out, so we cannot issue the certificate on it. Take the exam again, and if it happens again contact support from your account.');\n if(why==='gate:projsig')return T2('نتيجة المشروع اللي عندنا مش مطابقة، فمش بنقدر نصدر الشهادة عليها. سلّم المشروع تاني، ولو حصل نفس الحاجة كلم الدعم من حسابك.','The project result we have does not check out, so we cannot issue the certificate on it. Hand the project in again, and if it happens again contact support from your account.');\n return T2('مقدرناش نراجع نتيجتك دلوقتي، ودي مشكلة مؤقتة من عندنا. جرّب تاني بعد شوية، ولو فضلت كلم الدعم.','We could not check your result right now, and that is a temporary problem on our side. Try again in a little while, and if it keeps happening contact support.')}",
    "cert refusal messages",
    marker="gate:examsig')return T2(",
)
s = sub(
    s,
    "function isGate(j){return !!(j&&j.auto===false&&typeof j.why==='string'&&j.why.indexOf('gate:')===0)}",
    "function isGate(j){return !!(j&&typeof j.why==='string'&&j.why.indexOf('gate:')===0&&j.status!=='approved')}",
    "cert gate reply check",
    marker="function isRef(j)",
)
s = sub(
    s,
    "var GATE={},BUSY={};",
    "var GATE={},BUSY={},KCG='sl_cgw_';\nfunction remember(id,w){try{localStorage.setItem(KCG+id,w)}catch(e){}}\nfunction forget(id){try{localStorage.removeItem(KCG+id)}catch(e){}}\nfunction restore(){try{for(var i=0;i<localStorage.length;i++){var k=localStorage.key(i);if(k&&k.indexOf(KCG)===0){var id=k.slice(KCG.length),w=localStorage.getItem(k);if(w&&GATE[id]!==w)GATE[id]=w}}}catch(e){}}",
    "cert gate remember helpers",
)
s = sub(
    s,
    "if(q&&q.kind==='cert'&&q.certId){p.then(function(r){try{r.clone().json().then(function(j){\n    if(isGate(j)){GATE[q.certId]=j.why;toast(msg(j.why));paint()}else if(j&&GATE[q.certId]){delete GATE[q.certId];paint()}}).catch(function(){})}catch(e){}}).catch(function(){})}}}",
    "if(q&&q.kind==='cert'&&q.certId){p.then(function(r){try{r.clone().json().then(function(j){\n    if(isGate(j)){GATE[q.certId]=j.why;remember(q.certId,j.why);toast(msg(j.why));paint()}\n    else if(j&&j.ok!==false&&!j.why){delete GATE[q.certId];forget(q.certId);paint()}}).catch(function(){})}catch(e){}}).catch(function(){})}}}",
    "cert gate reply persist",
    marker="remember(q.certId,j.why)",
)
s = sub(
    s,
    "  if(isGate(j)){GATE[id]=j.why}else{delete GATE[id];toast(T2('بنجهّز شهادتك. حدّث الصفحة بعد لحظات.','Your certificate is being issued. Refresh in a moment.'))}",
    "  if(isGate(j)){GATE[id]=j.why;remember(id,j.why)}\n  else if(j&&j.ok!==false&&!j.why){delete GATE[id];forget(id);toast(T2('بنجهّز شهادتك. حدّث الصفحة بعد لحظات.','Your certificate is being issued. Refresh in a moment.'))}\n  else{toast(T2('مقدرناش نراجع نتيجتك دلوقتي. جرّب تاني بعد شوية.','We could not check your result right now. Try again in a little while.'))}",
    "cert gate retry reply",
    marker="remember(id,j.why)",
)
s = sub(
    s,
    "   else if(GATE[d.id]&&v.status&&v.status!=='pending'){delete GATE[d.id];ch=1}});",
    "   else if(GATE[d.id]&&v.status&&v.status!=='pending'){delete GATE[d.id];forget(d.id);ch=1}});",
    "cert gate scan clear",
    marker="forget(d.id)",
)
s = sub(
    s,
    "function run(){try{paint();scan()}catch(e){}}",
    "function obs(){try{var cl=D.getElementById('certList');if(cl&&!window.__lqCgObs){window.__lqCgObs=1;new MutationObserver(function(){try{paint()}catch(e){}}).observe(cl,{childList:true})}}catch(e){}}\nfunction run(){try{restore();obs();paint();scan()}catch(e){}}",
    "cert gate repaint on render",
)
s = sub(
    s,
    "window.__lqCgState=function(){return {g:GATE}};",
    "window.__lqCgState=function(){return {g:GATE}};\nwindow.__lqCgWhy=function(id){return GATE[id]?msg(GATE[id]):''};",
    "cert gate why accessor",
    marker="window.__lqCgWhy=",
)
s = sub(
    s,
    ": (c.auto ? tt(\"بنجهّز شهادتك. حدّث الصفحة بعد لحظات.\", \"Your certificate is being issued. Refresh in a moment.\") : tt(\"طلبك قيد المراجعة. هتظهر شهادتك هنا بعد اعتماد الفريق.\", \"Your request is under review. Your certificate will appear here once the team approves it.\"));",
    ": (c.auto ? ((window.__lqCgWhy && window.__lqCgWhy(c.id)) || tt(\"بنجهّز شهادتك. حدّث الصفحة بعد لحظات.\", \"Your certificate is being issued. Refresh in a moment.\")) : tt(\"طلبك قيد المراجعة. هتظهر شهادتك هنا بعد اعتماد الفريق.\", \"Your request is under review. Your certificate will appear here once the team approves it.\"));",
    "cert view pending reason",
)
s = sub(
    s,
    "lvToast(data.auto ? tt(\"بنجهّز شهادتك، ثواني.\", \"Issuing your certificate, a few seconds.\") : tt(\"وصل طلب الشهادة، هيتراجع من الفريق\", \"Certificate request sent for review\"));",
    "lvToast(data.auto ? tt(\"بنراجع نتيجتك، لحظة.\", \"Checking your result, one moment.\") : tt(\"وصل طلب الشهادة، هيتراجع من الفريق\", \"Certificate request sent for review\"));",
    "cert request toast",
)


# 12. the rest of the worker's refusal codes, grouped by what the student can do about them:
#     a quiz under the pass mark, a lesson or step not finished, a name the certificate will not
#     take, a course that is not issued automatically, and the codes that are our own fault.
#     "skip" (a manual request already waiting for review) and "bad" stay silent on purpose.
s = sub(
    s,
    "function msg(why){\n why=String(why||'');\n if(why==='gate:exam')return T2('شهادتك محتاجة إنك تنجح في الامتحان النهائي للكورس. افتح الكورس وخلّص الامتحان، وبعدها ارجع هنا واضغط «جرّب تاني».','Your certificate needs a pass in the course final exam. Open the course, finish the exam, then come back here and tap \"Try again\".');\n if(why==='gate:project')return T2('شهادتك محتاجة إن المشروع بتاعك يتسلّم ويعدّي المراجعة. افتح الكورس وخلّص خطوة المشروع، وبعد ما يتقبل ارجع هنا واضغط «جرّب تاني».','Your certificate needs your project handed in and passed in review. Open the course, finish the project step, and once it is accepted come back here and tap \"Try again\".');\n if(why==='gate:examsig')return T2('نتيجة الامتحان اللي عندنا مش مطابقة، فمش بنقدر نصدر الشهادة عليها. دخّل الامتحان تاني، ولو حصل نفس الحاجة كلم الدعم من حسابك.','The exam result we have does not check out, so we cannot issue the certificate on it. Take the exam again, and if it happens again contact support from your account.');\n if(why==='gate:projsig')return T2('نتيجة المشروع اللي عندنا مش مطابقة، فمش بنقدر نصدر الشهادة عليها. سلّم المشروع تاني، ولو حصل نفس الحاجة كلم الدعم من حسابك.','The project result we have does not check out, so we cannot issue the certificate on it. Hand the project in again, and if it happens again contact support from your account.');\n return T2('مقدرناش نراجع نتيجتك دلوقتي، ودي مشكلة مؤقتة من عندنا. جرّب تاني بعد شوية، ولو فضلت كلم الدعم.','We could not check your result right now, and that is a temporary problem on our side. Try again in a little while, and if it keeps happening contact support.')}",
    "function msg(why){\n why=String(why||'');\n if(why==='gate:exam')return T2('شهادتك محتاجة إنك تنجح في الامتحان النهائي للكورس. افتح الكورس وخلّص الامتحان، وبعدها ارجع هنا واضغط «جرّب تاني».','Your certificate needs a pass in the course final exam. Open the course, finish the exam, then come back here and tap \"Try again\".');\n if(why==='gate:project')return T2('شهادتك محتاجة إن المشروع بتاعك يتسلّم ويعدّي المراجعة. افتح الكورس وخلّص خطوة المشروع، وبعد ما يتقبل ارجع هنا واضغط «جرّب تاني».','Your certificate needs your project handed in and passed in review. Open the course, finish the project step, and once it is accepted come back here and tap \"Try again\".');\n if(why==='gate:examsig')return T2('نتيجة الامتحان اللي عندنا مش مطابقة، فمش بنقدر نصدر الشهادة عليها. دخّل الامتحان تاني، ولو حصل نفس الحاجة كلم الدعم من حسابك.','The exam result we have does not check out, so we cannot issue the certificate on it. Take the exam again, and if it happens again contact support from your account.');\n if(why==='gate:projsig')return T2('نتيجة المشروع اللي عندنا مش مطابقة، فمش بنقدر نصدر الشهادة عليها. سلّم المشروع تاني، ولو حصل نفس الحاجة كلم الدعم من حسابك.','The project result we have does not check out, so we cannot issue the certificate on it. Hand the project in again, and if it happens again contact support from your account.');\n if(why.indexOf('quiz:')===0)return T2('فيه درس في الكورس اختباره لسه أقل من درجة النجاح، والشهادة مش هتتصدر عليه. افتح الكورس، راجع الدرس وأعد الاختبار، وبعدها اضغط «جرّب تاني».','One of the course lessons has a quiz below the pass mark, so the certificate cannot be issued on it. Open the course, review that lesson and retake the quiz, then tap \"Try again\".');\n if(why.indexOf('notdone:')===0||why.indexOf('steps:')===0)return T2('فيه درس أو خطوة في الكورس لسه مش متسجلة إنها خلصت. افتح الكورس وكمّله للآخر، وبعدها اضغط «جرّب تاني».','A lesson or a step in the course is not marked as done yet. Open the course and finish it to the end, then tap \"Try again\".');\n if(why==='name')return T2('الاسم اللي طلبت بيه الشهادة مش مقبول: لازم يكون بحروف إنجليزية وكلمتين على الأقل. كلم الدعم من حسابك وهما يظبطوه، وبعدها جرّب تاني.','The name on your request is not accepted: it needs English letters and at least two words. Contact support from your account and they will fix it, then try again.');\n if(why==='off')return T2('الشهادة للكورس ده مش بتتصدر تلقائيًا. كلم الدعم من حسابك وهما يصدروها لك.','The certificate for this course is not issued automatically. Contact support from your account and they will issue it for you.');\n if(why==='nosig'||why==='busy'||why==='err'||why==='limit'||why==='nolessons'||why.indexOf('write:')===0)return T2('مقدرناش نصدر الشهادة دلوقتي، ودي مشكلة من عندنا مش منك. جرّب تاني بعد شوية، ولو فضلت كلم الدعم من حسابك.','We could not issue the certificate just now, and that is a problem on our side, not yours. Try again in a little while, and if it keeps happening contact support from your account.');\n return T2('مقدرناش نراجع نتيجتك دلوقتي، ودي مشكلة مؤقتة من عندنا. جرّب تاني بعد شوية، ولو فضلت كلم الدعم.','We could not check your result right now, and that is a temporary problem on our side. Try again in a little while, and if it keeps happening contact support.')}",
    "cert refusal messages: other codes",
    marker="why.indexOf('quiz:')===0",
)
s = sub(
    s,
    "function isGate(j){return !!(j&&typeof j.why==='string'&&j.why.indexOf('gate:')===0&&j.status!=='approved')}",
    "/* A refusal is any reply that carries a why code and is not an approval. skip (a manual\n   request already waiting for review) and bad (a malformed id) need no message: the card\n   already says the request is under review. */\nfunction isRef(j){var w=(j&&typeof j.why==='string')?j.why:'';if(!w||w==='skip'||w==='bad')return false;if(j&&j.status==='approved')return false;return true}",
    "cert refusal check: every code",
)
s = sub(
    s,
    "if(isGate(j)){GATE[q.certId]=j.why;remember(q.certId,j.why);toast",
    "if(isRef(j)){GATE[q.certId]=j.why;remember(q.certId,j.why);toast",
    "cert refusal call site: fetch",
)
s = sub(
    s,
    "if(isGate(j)){GATE[id]=j.why;remember(id,j.why)}",
    "if(isRef(j)){GATE[id]=j.why;remember(id,j.why)}",
    "cert refusal call site: retry",
)
s = sub(
    s,
    "&&isGate(v)){",
    "&&isRef(v)){",
    "cert refusal call site: scan",
)
s = sub(
    s,
    "esc(COURSES[id].autoCert ? tt(\"خلصت الكورس. شهادتك بتتصدر تلقائيًا.\", \"Course finished. Your certificate is issued automatically.\") : tt(\"خلصت الكورس. تقدر تطلب شهادتك.\", \"Course finished. You can request your certificate.\"))",
    "esc(COURSES[id].autoCert ? tt(\"خلصت الكورس. الشهادة بتتصدر بعد ما نتأكد إن كل المطلوب في الكورس خلص.\", \"Course finished. The certificate is issued once we confirm everything the course requires is done.\") : tt(\"خلصت الكورس. تقدر تطلب شهادتك.\", \"Course finished. You can request your certificate.\"))",
    "eligibility card promise",
)

io.open(path, "w", encoding="utf-8").write(s)
after = len(s.encode("utf-8"))
print("learn-patch: applied %d replacements, %d -> %d bytes" % (len(APPLIED), before, after))
