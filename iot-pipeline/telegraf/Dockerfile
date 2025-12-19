FROM telegraf:1.28

# Install Python and psycopg2
RUN apt-get update && \
    apt-get install -y python3 python3-pip && \
    pip3 install --no-cache-dir --break-system-packages psycopg2-binary && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*
