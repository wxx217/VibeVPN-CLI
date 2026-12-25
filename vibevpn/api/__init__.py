"""VibeVPN backend API client."""

from .account import (
    ensure_device_registered,
    login_user,
    logout_user,
    register_user_account,
)
from .client import ApiError, WebService
from .edge import DEFAULT_GROUP_ID, EdgeNode, get_edge_list
from .profile import ProfileInfo, get_profile
from .traffic import TrafficUsage, format_bytes, get_my_traffic_usage

__all__ = [
    "ApiError",
    "DEFAULT_GROUP_ID",
    "EdgeNode",
    "ProfileInfo",
    "TrafficUsage",
    "WebService",
    "ensure_device_registered",
    "format_bytes",
    "get_edge_list",
    "get_my_traffic_usage",
    "get_profile",
    "login_user",
    "logout_user",
    "register_user_account",
]
