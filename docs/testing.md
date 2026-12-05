# Testing

The `unittest` suite covers path forwarding, duplicate suppression, partition/recovery retry, packet validation, HMAC tamper detection, SQLite duplicate/expiry/quota/ack behavior, gateway policy, and seeded simulation invariants. Run `python -m unittest discover -s tests -v` after `python -m pip install -e .`. The current creation environment lacks a runnable Python interpreter, so local execution could not be verified; CI is configured to run the suite and notebook on pushes and pull requests.
