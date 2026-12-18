FROM node:20-alpine

WORKDIR /app/frontend

COPY package.json package-lock.json ./
RUN npm ci

COPY . ./

EXPOSE 5173

CMD ["sh", "-c", "exec npm run dev -- --host 0.0.0.0 --port \"${PORT:-5173}\" --strictPort"]