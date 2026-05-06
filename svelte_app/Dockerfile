FROM node:20-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
EXPOSE 5173
# Standard SvelteKit dev command with host binding for Docker
CMD ["npm", "run", "dev", "--", "--host"]
