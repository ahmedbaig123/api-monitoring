import requests
import time
from datetime import datetime
from backend.logger import logger

def check_api(url):
    start_time = time.time()

    try:
        response = requests.get(url, timeout=10)

        logger.info(
             f"API checked: {url} | Status: {response.status_code}"
                )
            


        response_time = round((time.time() - start_time) * 1000, 2)

        if response.status_code < 400:
            status = "UP"
        elif response.status_code < 500:
            status = "WARNING"

        else:
            status = "SERVER ERROR"

        return {
            "url": url,
            "status":status,
            "status_code": response.status_code,
            "response_time_ms":response_time,
            "checked_at":datetime.now().isoformat(),
            "error":None
        }
    except requests.exceptions.Timeout:
        logger.error(f"Timeout:{url}")
        return {
            "url": url,
            "status": "TIMEOUT",
            "status_code": None,
            "response_time_ms": round((time.time() - start_time) * 1000, 2),
            "checked_at": datetime.now().isoformat(),
            "error": "Request timed out"
        }

    except requests.exceptions.ConnectionError:
        logger.error(f"Connection error: {url}")
        return {
            "url": url,
            "status": "CONNECTION ERROR",
            "status_code": None,
            "response_time_ms": round((time.time() - start_time) * 1000, 2),
            "checked_at": datetime.now().isoformat(),
            "error": "Could not connect to server"
        }

    except requests.exceptions.RequestException as e:
        logger.exception(f"Request error: {url}")
        return {
            "url": url,
            "status": "ERROR",
            "status_code": None,
            "response_time_ms": round((time.time() - start_time) * 1000, 2),
            "checked_at": datetime.now().isoformat(),
            "error": str(e)
        }