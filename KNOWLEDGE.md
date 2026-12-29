cd ~/my-ai-model
ollama create my-mezzio -f Modelfile.my-mezzio
ollama run my-mezzio "Create a handler and factory that returns one record by id"


testing and check output:
====
ollama run qwen3.5:4b --think=false "Create a handler that returns one record by id"
ollama run my-mezzio --think=false "Create a handler that returns one record by id"



cd /home/amit/my-ai-model
python3 learn.py --name my-mezzio /home/amit/Dockers/projects/php


=================
cd /home/amit/my-ai-model
P=/home/amit/Dockers/projects/php

python3 learn.py --summary --threads 6 $P/AuthService
python3 learn.py --summary --threads 6 $P/DataExportApis
python3 learn.py --summary --threads 6 $P/FormFillerPkg
python3 learn.py --summary --threads 6 $P/FormGroupCreationApis
python3 learn.py --summary --threads 6 $P/FormMarkerPkg
python3 learn.py --summary --threads 6 $P/GlobalConstant
python3 learn.py --summary --threads 6 $P/HtmlBuilderPkg
python3 learn.py --summary --threads 6 $P/PdfCreationPkg
python3 learn.py --summary --threads 6 $P/ReportManagementPkg
python3 learn.py --summary --threads 6 $P/UserApisPkg
python3 learn.py --summary --threads 6 $P/frontend

=>2
python3 learn.py --merge --threads 6 --name my-mezzio

=================

ollama stop my-php-dev
ollama stop my-formmarkerpkg
ollama stop qwen2.5-coder:1.5b