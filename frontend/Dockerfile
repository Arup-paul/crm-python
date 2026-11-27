# Dev image for the Vite dev server (ADR 007). Production build/image: Phase 5.
FROM node:26-alpine

WORKDIR /app
# Everything below runs as the image's non-root `node` user (uid 1000, same as the host user). node_modules must
# belong to it: the named volume is seeded from this image, ownership included.
RUN chown node:node /app
USER node

# Lock file first, so editing source doesn't re-run the install (layer cache)
# .npmrc sets ignore-scripts=true: no dependency install script (postinstall, ...) ever runs. It holds no secrets
# and never may (it is committed). Explicit `npm run <x>` still works; its pre/post hooks don't run.
COPY --chown=node:node package.json package-lock.json .npmrc ./
RUN npm ci

COPY --chown=node:node . .

EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
