FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY index.html vite.config.ts tsconfig*.json ./
COPY public public
COPY src src
# Written into the browser bundle, so it is public by nature.
ARG VITE_API_URL
RUN test -n "$VITE_API_URL" || (echo "VITE_API_URL build argument is required" && false)
RUN VITE_API_URL="$VITE_API_URL" npm run build

FROM nginx:1.29-alpine
# The nginx image substitutes environment variables into templates at startup.
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
