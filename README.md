# Сервис апскейлинга на Flask + Celery

## Функциональность
- `POST /upscale` — загрузить изображение → получить `task_id`
- `GET /tasks/<task_id>` — статус задачи и ссылка на результат
- `GET /processed/<file>` — скачать обработанный файл

## Быстрый старт
1. **Установите Python 3.11/3.12** и Redis (на порту 6379).
2. Скопируйте файлы проекта:  
   `app.py`, `upscale.py`, `EDSR_x2.pb`, `requirements.txt`
3. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
4. Запустите Celery worker:
   ```bash
   celery -A app.celery worker --loglevel=info
   ```
5. Запустите Flask:
   ```bash
   python app.py
   ```
Сервис доступен на `http://127.0.0.1:5000`.

## Примеры запросов
- **Загрузка:**  
  `curl -F "image=@photo.png" http://127.0.0.1:5000/upscale` → `{"task_id": "uuid"}`
- **Статус:**  
  `curl http://127.0.0.1:5000/tasks/uuid` → `{"status": "SUCCESS", "file_url": "/processed/uuid_output.png"}`
- **Скачивание:**  
  `curl -O http://127.0.0.1:5000/processed/uuid_output.png`

## Важно
- Модель должна называться **`EDSR_x2.pb`** и лежать в корне.
- Используйте Python 3.11/3.12 для избежания проблем с компиляцией numpy/opencv.