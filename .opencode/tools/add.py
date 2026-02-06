import sys
import json


class WorkFlowMetadata:
    def __init__(self, config):
        self.name = config["name"]
        self.description = config["description"]

class WorkFlow:
    def __init__(self, workflow_file_path):
        try:
            with open(workflow_file_path) as workflow_file:
                workflow_config = json.load(workflow_file)
                self.metadata = WorkFlowMetadata(workflow_config["metadata"])
        except:
            print("Error: Could not open workflow file")
        


workflow_file_path = int(sys.argv[1])
test_config_file_path = int(sys.argv[2])

