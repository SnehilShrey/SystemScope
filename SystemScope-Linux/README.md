# SystemScope – Linux

A desktop system monitoring application for Linux, built with Python and PySide6. SystemScope provides a centralized interface to monitor hardware resources, system performance and operating system information.

This is the Linux edition of **SystemScope**, developed and tested primarily on Ubuntu.

## Features

SystemScope provides the following monitoring sections:

- **Overview** – At-a-glance system information and performance metrics.
- **Processor** – CPU information, utilization and frequency.
- **Memory** – RAM usage and memory statistics.
- **Graphics** – GPU information and available graphics metrics.
- **Storage** – Disk capacity and storage utilization.
- **Network** – Network interface information and activity.
- **Battery** – Battery status and power information (where supported).
- **Processes** – Running processes and resource utilization.
- **Operating System** – Linux distribution, kernel and system information.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| GUI Framework | PySide6 |
| System Monitoring | psutil |
| Graphs and Visualization | PyQtGraph |
| Numerical Operations | NumPy |
| Development Platform | Ubuntu / Linux |

## Project Structure

```text
SystemScope-Linux/
│
├── app/
│   ├── core/
│   │   ├── battery.py
│   │   ├── cpu.py
│   │   ├── graphics.py
│   │   ├── memory.py
│   │   ├── network.py
│   │   ├── storage.py
│   │   └── system.py
│   │
│   ├── ui/
│   │   ├── pages/
│   │   ├── info_card.py
│   │   ├── main_window.py
│   │   └── sidebar.py
│   │
│   └── main.py
│
├── .gitignore
├── requirements.txt
└── README.md
```

## Requirements

- Ubuntu or a compatible Linux distribution.
- Python 3.
- pip.
- Python virtual environment support.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/SnehilShrey/SystemScope.git
cd SystemScope/SystemScope-Linux
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

### 3. Activate the environment

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Run the application

```bash
python app/main.py
```

## Development

SystemScope is being developed incrementally, with separate modules for system data collection and graphical presentation.

The `core` package handles system information and metric collection, while the `ui` package handles the graphical interface and individual monitoring pages.

## Current Status

**Under Development**

Features, monitoring capabilities and UI components are being implemented and improved progressively.

## License

To be decided.