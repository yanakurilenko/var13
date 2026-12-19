% Warehouse inventory thresholds
(def MIN_STOCK 5)
(def MAX_STOCK $[MIN_STOCK * 10])
(def ZONES '(1 2 3))
(def EXTRA_ZONES '(4 5))
(def ALL_ZONES $[concat(ZONES, EXTRA_ZONES)])
