import sys
import logging

logger = logging.getLogger('pa')
logger.setLevel(logging.DEBUG)
sh = logging.StreamHandler(sys.stdout)
formatter = logging.Formatter('[%(asctime)s] %(levelname)s [%(filename)s] %(message)s', datefmt='%H:%M:%S')
sh.setFormatter(formatter)
logger.addHandler(sh)
