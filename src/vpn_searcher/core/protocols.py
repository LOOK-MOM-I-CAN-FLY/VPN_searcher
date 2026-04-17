from enum import StrEnum


class Protocol(StrEnum):
    VMESS = "vmess"
    VLESS = "vless"
    TROJAN = "trojan"
    SHADOWSOCKS = "ss"
    HYSTERIA2 = "hy2"
    HTTP = "http"
    HTTPS = "https"
    SOCKS5 = "socks5"
