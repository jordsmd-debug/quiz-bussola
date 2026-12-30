FROM nginx:alpine

LABEL version="1.0.0"
LABEL description="Quiz da Bussola Astrologica (viagem astral + carta + VSL + oferta)"

COPY nginx.conf /etc/nginx/conf.d/default.conf

# So a pasta site/ vai para o ar. Os videos em videos/ sao copia de seguranca.
COPY site/ /usr/share/nginx/html/

EXPOSE 80 3000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD wget -q -O - http://127.0.0.1/health || exit 1

CMD ["nginx", "-g", "daemon off;"]
