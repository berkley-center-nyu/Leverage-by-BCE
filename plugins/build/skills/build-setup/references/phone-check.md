# The phone check (Phone app kit, optional)

Read only when the student asks for it after `/build-check` passed with nothing left to fix (Setup typed again). The rest of the kit is `kit-phone.md`.

## The phone check

- Do (only if asked, Check done with nothing left to fix): Expo Go on the phone, logged in to the same free Expo account as the laptop. The student runs `npx expo login` (it asks for a password) and `npx expo start --port 8082` in `product/`, in their own terminal (the web preview keeps 8081), and scans the QR code. If it fails (often on public Wi-Fi), `npx expo start --port 8082 --tunnel`.
- Ask: "Type exactly what your phone's screen shows, every word you can see." Record `setup.phone` as `{ "state": "seen by the student", "words": "<their words>" }`. No tool can see a phone, so the page marks it student-reported.
- Not verified yet: the connection on NYU Wi-Fi, and which SDK the App Store's Expo Go opens. If it fails in class, the web preview is enough; tell the course team.
- Why: "Seeing it on a phone shows how it feels in someone's hand."
