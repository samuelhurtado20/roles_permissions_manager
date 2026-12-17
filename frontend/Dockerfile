FROM node:20-alpine

WORKDIR /app/frontend

ENV NODE_ENV=production

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --omit=dev

COPY frontend/ ./

EXPOSE 5173

CMD ["npm", "run", "dev"]