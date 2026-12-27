# Buổi 1: Dockerfile đầu tiên cho Python FastAPI
FROM python:3.12-slim

# Không tạo tệp .pyc và ghi nhật ký trực tiếp ra stdout và stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Cài thư viện trước khi sao chép mã nguồn để Docker có thể dùng lại lớp này
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Sao chép mã nguồn backend
COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
