# sarmad.qd.je

Static site for Sarmad, served at https://www.sarmad.qd.je/.

## Layout

Pages sit at the repository root: `index.html` (home), `learn.html` (courses),
`anqudni.html`, `hospital.html`, `tsnet.html` and `verify.html`, with the
`najdetak/`, `id/`, `yaqez/`, `booklets/` and `videos/` folders holding the
rest.

## Deploy

Pushing to `main` runs `.github/workflows/firebase-hosting.yml`, which
publishes the site through Firebase Hosting. A change is usually live about a
minute after the push.
