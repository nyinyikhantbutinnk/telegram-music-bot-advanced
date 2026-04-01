FROM python:3.11-slim-buster

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN apt-get update && apt-get install -y ffmpeg

COPY advanced_music_bot.py .

ENV TOKEN="8658732625:AAEkqcOxmcgd8VkvwF5P1RQ2WVBNNfOGp-s"

CMD ["python3", "advanced_music_bot.py"]
