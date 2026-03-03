# Quality Sweeping Service Website Viewer

This repository now includes a lightweight local viewer/proxy so you can open the current website in a controlled environment.

## Start the viewer

```bash
python website_viewer.py --target "https://sites.google.com/site/qualitysweepingservice/"
```

Then open:

- `http://127.0.0.1:8787`

## Why this helps

- Gives you a single local URL to test/view from.
- Includes a proxied tab option if direct iframe embedding is blocked.
- Lets you switch target URL from the top input bar.

## Optional host/port

```bash
python website_viewer.py --host 0.0.0.0 --port 8787 --target "https://sites.google.com/site/qualitysweepingservice/"
```

