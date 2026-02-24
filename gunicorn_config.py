# gunicorn_config.py

import os
import multiprocessing

# Binding
bind = "0.0.0.0:8000"

# Workers
workers = multiprocessing.cpu_count() * 2 + 1
threads = 2
worker_class = "gthread"

# Logging
accesslog = "-"  # stdout
errorlog = "-"   # stderr
loglevel = "info"

# Timeout
timeout = 120

# Reload
reload = False

# Trust proxy headers (e.g. from Nginx)
forwarded_allow_ips = '*'
