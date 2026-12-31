# The browser of the end-to-end tests; the version is the one of
# @playwright/test in mini_app/package.json.
FROM mcr.microsoft.com/playwright:v1.66.1-noble
WORKDIR /work
RUN npm install --no-save --no-audit --no-fund @playwright/test@1.66.1
COPY playwright.config.ts ./
CMD ["npx", "playwright", "test"]
