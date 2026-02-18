FROM public.ecr.aws/lambda/python:3.10

COPY requirements.txt ${LAMBDA_TASK_ROOT}/

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt

# Copy BOTH handlers
COPY lambda_function.py ${LAMBDA_TASK_ROOT}/
COPY agent_handler.py ${LAMBDA_TASK_ROOT}/

CMD ["agent_handler.lambda_handler"]