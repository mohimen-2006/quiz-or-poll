"""Sample content seeded on start.

v1.0 / v1.1 samples are seeded only on an empty database (same as before).
The v1.2 batch is added ONCE to any database (new or upgraded) and remembered in
the `seed_batches` table, so questions an admin deletes later don't come back.
"""

# ---- v1.0: 2 polls  /  v1.1: 2 quizzes (kept exactly as before) ----
BASE_POLLS = [
    ("Which deployment method do you prefer?",
     ["Virtual Machine", "Docker", "Kubernetes", "Hybrid"]),
    ("Best database for small web apps?", ["SQLite", "PostgreSQL", "MySQL"]),
]

BASE_QUIZZES = [
    ("Which Kubernetes object keeps a fixed number of pod replicas running?",
     ["Service", "Deployment", "ConfigMap", "Secret"], 1),
    ("Which Docker feature keeps database data after a container is removed?",
     ["Network", "Image", "Volume", "Port mapping"], 2),
]

# ---- v1.2: 10 more polls + 14 more quizzes ----
V12_BATCH = "v1.2-more-questions"

V12_POLLS = [
    ("Which programming language do you enjoy the most?",
     ["Python", "Java", "C++", "JavaScript", "Go"]),
    ("Which operating system do you use for development?",
     ["Windows", "Ubuntu / Linux", "macOS", "WSL on Windows"]),
    ("Which code editor / IDE do you use most?",
     ["VS Code", "IntelliJ IDEA", "PyCharm", "Vim / Neovim", "Eclipse"]),
    ("Which virtualization software do you use for VMs?",
     ["VMware Workstation", "VirtualBox", "Hyper-V", "None"]),
    ("Which cloud provider would you like to learn?",
     ["AWS", "Microsoft Azure", "Google Cloud", "DigitalOcean"]),
    ("Which CI/CD tool do you prefer?",
     ["GitHub Actions", "GitLab CI", "Jenkins", "CircleCI"]),
    ("How do you prefer to study for exams?",
     ["Alone", "With friends", "Online videos", "Practice problems"]),
    ("Which web framework would you pick for a new project?",
     ["Flask", "Django", "Spring Boot", "Express.js", "ASP.NET Core"]),
    ("What time do you code best?",
     ["Early morning", "Afternoon", "Evening", "After midnight"]),
    ("Which topic should the next lab cover?",
     ["Monitoring (Prometheus)", "Ansible", "Terraform", "Helm charts"]),
]

# (question, options, index of the correct option)
V12_QUIZZES = [
    ("Which command lists running Docker containers?",
     ["docker images", "docker ps", "docker run", "docker build"], 1),
    ("What is the smallest deployable unit in Kubernetes?",
     ["Node", "Pod", "Container", "Cluster"], 1),
    ("Which file describes the steps to build a Docker image?",
     ["docker-compose.yml", "Dockerfile", "requirements.txt", "Makefile"], 1),
    ("Which Kubernetes object exposes pods behind one stable IP / DNS name?",
     ["Service", "Deployment", "ReplicaSet", "Namespace"], 0),
    ("What is the default port of PostgreSQL?",
     ["3306", "5432", "27017", "8080"], 1),
    ("Which HTTP status code means 'Not Found'?",
     ["200", "301", "404", "500"], 2),
    ("Which HTTP method is normally used to submit a form that creates data?",
     ["GET", "POST", "HEAD", "OPTIONS"], 1),
    ("Which software runs on the host and manages virtual machines?",
     ["Hypervisor", "Compiler", "Load balancer", "Web server"], 0),
    ("Which Kubernetes object scales pods automatically based on CPU usage?",
     ["HorizontalPodAutoscaler", "ConfigMap", "Ingress", "PersistentVolume"], 0),
    ("Which git command creates a new branch and switches to it?",
     ["git merge feature", "git checkout -b feature", "git push feature", "git clone feature"], 1),
    ("What does SQL stand for?",
     ["Structured Query Language", "Simple Question Language",
      "Server Query Logic", "Sequential Query List"], 0),
    ("In this project, which server sits in front of Gunicorn as a reverse proxy?",
     ["Apache", "Nginx", "Tomcat", "IIS"], 1),
    ("Which kubectl command shows the pods in the current namespace?",
     ["kubectl get pods", "kubectl run pods", "kubectl apply pods", "kubectl logs pods"], 0),
    ("Which database constraint stops a user from voting twice on the same poll here?",
     ["FOREIGN KEY", "CHECK", "UNIQUE (user_id, poll_id)", "DEFAULT"], 2),
]
