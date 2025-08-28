FROM node:20-alpine
WORKDIR /app
COPY package.json tsconfig.json ./
RUN npm install --omit=dev=false
COPY src ./src
EXPOSE 8082
CMD ["npm", "run", "dev"]
