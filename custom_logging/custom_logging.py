import sys, os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import logging
import os
from logging.handlers import RotatingFileHandler
from threading import Lock

from config.read_properties import ReadConfig


class CustomLog:
    """
    Centralized, customizable logger.

    Usage:
        from your_module import CustomLog
        logger = CustomLog("data_processing").get_logger()
        logger.info("Processing started.")
    """

    def __init__(self, domain: str):
        self.domain = domain

        # Configure logging only once (safe to call multiple times)
        self._configure_logging()

    @staticmethod
    def _configure_logging():
        log_dir = ReadConfig.get_log_dir()
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.join(log_dir, "app.log")

        if not logging.getLogger().handlers:  # prevents duplicate handlers
            logging.basicConfig(
                level=logging.INFO,
                format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
                handlers=[
                    logging.FileHandler(log_file, mode="a"),
                    logging.StreamHandler(),
                ],
            )

    def get_logger(self):
        """Return a logger tagged with the given domain."""
        logger = logging.getLogger(self.domain)
        return logger


# _lock = Lock()
# _initialized_loggers = set()

# def __init__(self, name: str = "app", level: int = logging.INFO):
#     self.name = name
#     self.log_dir = ReadConfig.get_log_dir()
#     self.level = level
#     self.logger = logging.getLogger(self.name)
#     self._setup_logger()

# def _setup_logger(self):
#     # Ensure directory exists
#     os.makedirs(self.log_dir, exist_ok=True)
#     # log_file = os.path.join(self.log_dir, f"{self.name}.log")
#     log_file = os.path.join(self.log_dir, f"app.log")

#     # Prevent duplicate setup for the same logger
#     if self.name in self._initialized_loggers:
#         return

#     with self._lock:
#         # Double-check inside lock (thread-safe)
#         if self.name in self._initialized_loggers:
#             return

#         self.logger.setLevel(self.level)
#         formatter = logging.Formatter(
#             "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
#             datefmt="%Y-%m-%d %H:%M:%S"
#         )

#         # # Console handler
#         # console_handler = logging.StreamHandler()
#         # console_handler.setFormatter(formatter)
#         # console_handler.setLevel(self.level)

#         # Rotating file handler
#         file_handler = RotatingFileHandler(
#             log_file, maxBytes=10*1024*1025, backupCount=5, encoding="utf-8"
#         )
#         file_handler.setFormatter(formatter)
#         file_handler.setLevel(self.level)

#         # self.logger.addHandler(console_handler)
#         self.logger.addHandler(file_handler)

#         # Mark this logger as initialized
#         self._initialized_loggers.add(self.name)

# def get_logger(self):
#     return self.logger
