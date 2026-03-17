import os
import uuid
from flask import Flask, request, jsonify, send_file
from celery import Celery
from upscale import upscale

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['PROCESSED_FOLDER'] = 'processed'
app.config['MODEL_PATH'] = 'EDSR_x2.pb'
app.config['CELERY_BROKER_URL'] = 'redis://localhost:6379/0'
app.config['CELERY_RESULT_BACKEND'] = 'redis://localhost:6379/0'

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)

celery = Celery(app.name, broker=app.config['CELERY_BROKER_URL'])
celery.conf.update(app.config)

@celery.task(bind=True)
def upscale_task(self, input_path, output_path, model_path):
    try:
        upscale(input_path, output_path, model_path)
        return {'status': 'SUCCESS', 'output_path': output_path}
    except Exception as e:
        self.update_state(state='FAILURE', meta={'error': str(e)})
        raise

@app.route('/upscale', methods=['POST'])
def upscale_endpoint():

    if 'image' not in request.files:
        return jsonify({'error': 'No image file provided'}), 400

    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'Empty filename'}), 400

    task_id = str(uuid.uuid4())

    input_filename = f"{task_id}_input.png"
    input_path = os.path.join(app.config['UPLOAD_FOLDER'], input_filename)
    file.save(input_path)

    output_filename = f"{task_id}_output.png"
    output_path = os.path.join(app.config['PROCESSED_FOLDER'], output_filename)

    # Запуск задачи Celery
    upscale_task.apply_async(
        args=[input_path, output_path, app.config['MODEL_PATH']],
        task_id=task_id
    )

    return jsonify({'task_id': task_id}), 202

@app.route('/tasks/<task_id>', methods=['GET'])
def get_task_status(task_id):

    task = upscale_task.AsyncResult(task_id)

    response = {'task_id': task_id, 'status': task.state}

    if task.state == 'SUCCESS':
        output_filename = f"{task_id}_output.png"
        response['file_url'] = f"/processed/{output_filename}"
    elif task.state == 'FAILURE':
        response['error'] = str(task.info)

    return jsonify(response)

@app.route('/processed/<filename>', methods=['GET'])
def get_processed_file(filename):
    file_path = os.path.join(app.config['PROCESSED_FOLDER'], filename)
    if not os.path.exists(file_path):
        return jsonify({'error': 'File not found'}), 404
    return send_file(file_path, as_attachment=True, download_name=filename)

if __name__ == '__main__':
    app.run(debug=True)