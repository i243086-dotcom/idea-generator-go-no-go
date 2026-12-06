FROM node:24.23.0-alpine AS build
WORKDIR /app/services/ui
COPY services/ui/package.json services/ui/package-lock.json ./
RUN npm ci --no-fund --no-audit
COPY services/ui ./
COPY schemas/json /app/schemas/json
COPY tests/schemas/fixtures /app/tests/schemas/fixtures
RUN npm run generate:types && npm run build

FROM nginxinc/nginx-unprivileged:1.28-alpine AS runtime
COPY services/ui/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/services/ui/dist /usr/share/nginx/html
USER 101:101
EXPOSE 8080
