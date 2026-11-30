FROM node:22-bookworm-slim
WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/index.html web/tsconfig.json web/vite.config.ts ./
COPY web/src ./src
COPY web/public ./public
COPY contracts/izipizi-catalog.json /app/contracts/izipizi-catalog.json
COPY contracts/izipizi-feedback.json /app/contracts/izipizi-feedback.json
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
