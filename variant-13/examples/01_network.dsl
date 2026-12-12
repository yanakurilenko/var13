% Network service configuration
(def PORTS '(80 443 8080))
(def BASE_PORT 8000)
(def ADMIN_PORT $[BASE_PORT + 1])
(def EXTRA_PORTS '(9000))
(def ALL_PORTS $[concat(PORTS, EXTRA_PORTS)])
