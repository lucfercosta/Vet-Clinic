from mysql.connector import connect

def get_connection():
    MAC_HOST = "192.168.64.17"
    IEFP_HOST = "62.28.39.135"
    USER = "efa0125"
    PASSWORD = "123.Abc"
    DATABASE = "efa0125_25_vet_clinic"

    return connect(host=IEFP_HOST, user=USER, password=PASSWORD, database=DATABASE)