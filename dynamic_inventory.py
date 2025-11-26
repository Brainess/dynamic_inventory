#!/usr/bin/env python3
import json
import psycopg2
import os
from configparser import ConfigParser

def read_credentials():
    config_path = os.path.expanduser('~/.ailab/credentials')
    
    if not os.path.exists(config_path):
        raise Exception(f"Configuration file not found: {config_path}")
    
    config = ConfigParser()
    config.read(config_path)
    
    if 'cmdb' not in config:
        raise Exception("Section [cmdb] not found in configuration file")
    
    db_user = config.get('cmdb', 'username')
    db_pass = config.get('cmdb', 'password')
    
    if not db_user or not db_pass:
        raise Exception("Database credentials not found in configuration file")
    
    return db_user, db_pass

class PgInventory:
    def __init__(self):

        db_user, db_pass = read_credentials()

        try:
            self.connection = psycopg2.connect(
                host="...",
                port="5432",
                database="cmdb",
                user=f"{db_user}",
                password=f"{db_pass}"
            )
        except Exception as e:
            if "password authentication failed" in str(e):
                print("Invalid password. Please check your credentials.")
            else:
                print(f"Error connecting to PostgreSQL: {e}")

    def get_hosts(self):
        query = """
            SELECT 
                name,
                public_ip, 
                public_port,
                tags
            FROM inventory.ai_lab
            WHERE platform='cloud'
        """
        with self.connection.cursor() as cursor:
            try:
                cursor.execute(query)
            except Exception as e:
                print(f'Error executing query: {e}')
            return cursor.fetchall()

    def generate_inventory(self):
        hosts_data = self.get_hosts()

        all_tags = []
        for host in hosts_data:
            tags = [tag.strip() for tag in host[3].split(',')]
            all_tags.extend(tags)

        unique_tags = list(set(all_tags))

        uni_ansible_creds_dict = { 
            "ansible_become": "yes",           
        }

        inventory = {"all": {"hosts": [], "vars": uni_ansible_creds_dict}}
        for tag in unique_tags:
            inventory[tag] = {"hosts": [], "vars": uni_ansible_creds_dict}
        inventory["_meta"] = {"hostvars": {}}
        
        for host in hosts_data:
            hostname  = host[0]
            host_ip   = host[1]
            host_port = host[2]
            tags = [string.strip() for string in host[3].split(',')]
            inventory["all"]["hosts"].append(hostname)
            for tag in tags:
                inventory[tag]["hosts"].append(hostname)
            inventory["_meta"]["hostvars"][hostname] = {"ansible_host": f"{host_ip}", "ansible_port": f"{host_port}"}

        return inventory

if __name__ == "__main__":
    inventory = PgInventory()
    
    print(json.dumps(inventory.generate_inventory(), indent=2))
    
