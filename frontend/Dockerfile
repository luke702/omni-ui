FROM node:18-alpine AS builder
WORKDIR /app
COPY package.json ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
# 复制扩展插件包
COPY recorder_extension.zip /usr/share/nginx/html/recorder_extension.zip
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
