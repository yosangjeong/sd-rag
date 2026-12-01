"""The OpenSearch client. Locally it uses plain HTTP. In AWS it uses HTTPS, and every
request is signed with AWS credentials (IAM).

AWS OpenSearch Service checks each request by its SigV4 signature. The signature is
made with the ECS task role's credentials, which boto3 keeps fresh. So there is no
password that could leak.
"""

from urllib.parse import urlparse

import boto3
from opensearchpy import OpenSearch, Urllib3AWSV4SignerAuth

# How many connections are kept open. Searcher.wide sends up to 8 searches at once.
# urllib3 keeps only 1 by default, so each round of searches opened 7 new TLS
# connections in AWS.
POOL = 16


def make_client(url: str, region: str, timeout: int = 60) -> OpenSearch:
    """An OpenSearch client for `url`: signed if it is an AWS address, plain if not."""
    u = urlparse(url)
    if not u.hostname or not u.hostname.endswith(".amazonaws.com"):
        # a local OpenSearch: plain HTTP, no signing
        return OpenSearch(hosts=[url], timeout=timeout, pool_maxsize=POOL)
    # AWS: every request is signed with this process's AWS credentials
    credentials = boto3.Session().get_credentials()
    auth = Urllib3AWSV4SignerAuth(credentials, region, "es")
    return OpenSearch(
        hosts=[{"host": u.hostname, "port": 443}],
        http_auth=auth,
        use_ssl=True,
        verify_certs=True,
        timeout=timeout,
        pool_maxsize=POOL,
    )
