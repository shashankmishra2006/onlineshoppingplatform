# Shopora

A responsive e-commerce demo website built with HTML, CSS and JavaScript.

## GitHub Pages

1. Create a GitHub repository.
2. Upload `index.html` to the repository.
3. Open repository **Settings > Pages**.
4. Under **Build and deployment**, select **Deploy from a branch**.
5. Choose the `main` branch and `/ (root)` folder.
6. Save and wait for GitHub Pages to publish the site.

On GitHub Pages, the site runs as a static demo. Product and cart data are
stored in the visitor's browser.

## Local backend

The optional Python backend provides server-side carts and saved orders.

```bash
py -3 server.py
```

Open `http://localhost:8000`.

`server.py` stores confirmed orders in `orders.json`.
