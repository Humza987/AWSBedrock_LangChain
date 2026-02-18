import logging
import watchtower
from config import config
import json
from datetime import datetime

def setup_logger(name="aml-rag", use_cloudwatch=True):
    """Setup logger with CloudWatch integration."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    # Console handler (always)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(
        logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    )
    logger.addHandler(console_handler)
    
    # CloudWatch handler (optional)
    if use_cloudwatch:
        try:
            cw_handler = watchtower.CloudWatchLogHandler(
                log_group="/aws/aml-rag-agent",
                stream_name="app-logs",
                use_queues=True
            )
            logger.addHandler(cw_handler)
            logger.info("CloudWatch logging enabled")
        except Exception as e:
            logger.warning(f"CloudWatch logging disabled: {e}")
    
    return logger

def log_query_metrics(query: str, response: str, retrieval_docs: int, latency: float, model: str):
    """Log structured metrics to CloudWatch."""
    logger = setup_logger()
    
    metrics = {
        "timestamp": datetime.utcnow().isoformat(),
        "query_length": len(query),
        "response_length": len(response),
        "docs_retrieved": retrieval_docs,
        "latency_ms": round(latency, 2),
        "model": model,
        "service": "aml-rag"
    }
    
    logger.info(f"METRICS: {json.dumps(metrics)}")
    return metrics