FROM python:3.12-slim
WORKDIR /app
COPY requirements*.txt .
RUN pip install --no-cache-dir -r requirements.txt
ARG WITH_AI=0
RUN if [ "$WITH_AI" = "1" ]; then pip install --no-cache-dir torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir -r requirements-ai.txt; fi
RUN useradd -m -u 1000 analyst && install -d -o analyst -g analyst /home/analyst/cache
COPY archive/app.py archive/app.py
COPY app.py financial.py companies.json start_ai.py ./
COPY server/report.html server/report.html
USER analyst
EXPOSE 7860
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","7860"]
