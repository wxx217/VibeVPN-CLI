from vibevpn.api import crypto
from vibevpn.api.client import plaintext_api_name


def test_md5_hex():
    assert crypto.md5_hex("abc") == "900150983cd24fb0d6963f7d28e17f72"


def test_plaintext_api_suffix():
    assert plaintext_api_name("LoginUser") == "LoginUser_LN"
    assert plaintext_api_name("LoginUser_LN") == "LoginUser_LN"
    assert plaintext_api_name("GetEdgeListWithGroup") == "GetEdgeListWithGroup_LN"
