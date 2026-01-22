# --- Build Stage ---
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
# This line is important. It makes the secrets folder available for the final stage.
COPY ./secrets ./secrets
RUN npm run build

# --- Serve Stage ---
FROM nginx:stable-alpine
# Copy the password file from the builder stage
COPY --from=builder /app/secrets/.htpasswd /etc/nginx/secrets/.htpasswd
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]