"""Conduit — an AWS-style data integration platform that runs locally.

The pipeline moves operational records (customers, orders) from object
storage through validation and transformation into a warehouse, then
answers analytical queries over the warehouse. The storage backend is an
abstraction: the local filesystem backend ships here, and an S3 backend
can be dropped in behind the same interface without touching the
pipeline code.
"""

__version__ = "0.1.0"
