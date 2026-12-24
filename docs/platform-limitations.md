# Platform limitations

Android background execution and radio APIs vary by OS release and hardware. iOS constrains background work and peer networking; MultipeerConnectivity is not a general-purpose always-on routing substrate. Bluetooth MTU and throughput are limited, and Wi-Fi Direct/Aware availability varies. This repository contains no native mobile code, discovery adapter, or physical transport. A future platform prototype must detect capabilities at runtime and explain degraded modes.
