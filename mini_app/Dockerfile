# Stage 1 — build
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# module folders (build context "extensions"); prebuild copies their Mini App parts
COPY --from=extensions . /extensions
# the shared text catalogs (build context "locales"), collected by prebuild too
COPY --from=locales . /locales
RUN npm run build

# Stage 2 — serve (NO Node.js in production)
FROM nginx:1.30-alpine
# fixes of the packages that are newer than the image
RUN apk upgrade --no-cache
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
