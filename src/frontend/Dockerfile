FROM node:20.20.2-alpine@sha256:fb4cd12c85ee03686f6af5362a0b0d56d50c58a04632e6c0fb8363f609372293 AS dependencies

WORKDIR /workspace/src/frontend

COPY src/frontend/package.json src/frontend/package-lock.json ./
RUN npm ci


FROM dependencies AS test

COPY src/frontend/ ./
COPY tests/frontend/ /workspace/tests/frontend/

CMD ["sh", "-c", "npm run lint && npm run test:run && npm run build"]


FROM dependencies AS build

COPY src/frontend/ ./

# Default to a relative API path so the reverse-proxy can route it.
ARG VITE_BASE_API_URL=/api
ENV VITE_BASE_API_URL=$VITE_BASE_API_URL

RUN npm run build


FROM nginx:1.27.5-alpine@sha256:65645c7bb6a0661892a8b03b89d0743208a18dd2f3f17a54ef4b76fb8e2f2a10 AS runtime

COPY src/frontend/nginx/default.conf /etc/nginx/conf.d/default.conf
COPY --from=build /workspace/src/frontend/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
