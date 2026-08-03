import json

def parse_config_file(config_file_path):
    """
    Parses the JSON configuration file and returns it as a dictionary.
    """
    with open(config_file_path, 'r') as config_file:
        return json.load(config_file)
