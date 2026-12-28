# Security

## Reporting a vulnerability

Do not open a public issue. Use GitHub's private reporting: in the repository's
[Security](https://github.com/Kei333x/pixakeet/security/advisories/new) tab choose "Report a vulnerability".
The report stays visible only to you and to the maintainer.

If you can, include:

- the Pixakeet and Windows versions;
- the steps to reproduce the problem (a test image helps, without personal data);
- what an attacker gains.

Pixakeet is a hobby project with no guaranteed response time. Fixes land in the latest published version: earlier
versions are not updated.

## What counts as a vulnerability

- An image that runs code, or that makes Pixakeet write outside the folder you chose.
- A photo overwritten or deleted without the confirmation the app promises.
- Location or other metadata left in a file that Pixakeet reports as cleaned.
- The API key, or the data read by the AI, readable by another Windows user or sent anywhere other than OpenRouter.
- Photos sent online by anything other than *Recognize*.

Out of scope: vulnerabilities in Pillow, libheif or the other [components](THIRD-PARTY-NOTICES.txt) themselves (report
them to those projects, but do tell us if an update is needed here), and the fact that the exe is not digitally signed.
