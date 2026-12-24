# La build produce solo file statici, uguali per ogni processore: si esegue sempre
# sull'architettura del computer, anche quando l'immagine finale è per un'altra.
FROM --platform=$BUILDPLATFORM node:24-alpine AS base
WORKDIR /srv
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .

FROM base AS test
CMD ["npm", "test"]

FROM base AS build
RUN npm run build

# nginx eseguito da un utente senza privilegi, sulla porta 8080.
FROM nginxinc/nginx-unprivileged:stable-alpine AS runtime
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /srv/dist /usr/share/nginx/html
