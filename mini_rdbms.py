import re
from collections import defaultdict

class Table:
    def __init__(self, name, columns, primary_key=None, unique_keys=None):
        self.name = name
        self.columns = columns  # {col: type}
        self.primary_key = primary_key
        self.unique_keys = unique_keys or []
        self.rows = []
        self.indexes = defaultdict(dict)

    def insert(self, row):
        for col in self.columns:
            if col not in row:
                raise Exception(f"Missing column {col}")

        if self.primary_key:
            pk = row[self.primary_key]
            if pk in self.indexes[self.primary_key]:
                raise Exception("Duplicate primary key")

        for uk in self.unique_keys:
            val = row[uk]
            if val in self.indexes[uk]:
                raise Exception(f"Duplicate unique key: {uk}")

        self.rows.append(row)

        for col in [self.primary_key] + self.unique_keys:
            if col:
                self.indexes[col][row[col]] = row

    def select(self, where=None):
        if not where:
            return self.rows
        col, val = where
        if col in self.indexes:
            return [self.indexes[col].get(val)] if val in self.indexes[col] else []
        return [r for r in self.rows if r[col] == val]

    def update(self, where, updates):
        updated = 0
        for row in self.rows:
            if row[where[0]] == where[1]:
                row.update(updates)
                updated += 1
        return updated

    def delete(self, where):
        before = len(self.rows)
        self.rows = [r for r in self.rows if r[where[0]] != where[1]]
        return before - len(self.rows)


class Database:
    def __init__(self):
        self.tables = {}

    def execute(self, sql):
        sql = sql.strip()

        # CREATE TABLE
        if sql.startswith("CREATE TABLE"):
            name = re.findall(r"CREATE TABLE (\w+)", sql)[0]
            inside = re.findall(r"\((.*)\)", sql)[0]
            parts = [p.strip() for p in inside.split(",")]

            columns = {}
            pk = None
            unique = []

            for p in parts:
                if p.startswith("PRIMARY KEY"):
                    pk = p.split()[2]
                elif "UNIQUE" in p:
                    col = p.split()[0]
                    columns[col] = p.split()[1]
                    unique.append(col)
                else:
                    col, typ = p.split()
                    columns[col] = typ

            self.tables[name] = Table(name, columns, pk, unique)
            return f"Table {name} created"

        # INSERT
        if sql.startswith("INSERT"):
            name = re.findall(r"INSERT INTO (\w+)", sql)[0]
            values = re.findall(r"\((.*)\)", sql)[0]
            values = [v.strip().strip("'") for v in values.split(",")]

            table = self.tables[name]
            row = dict(zip(table.columns.keys(), values))
            table.insert(row)
            return "Inserted"

        # SELECT
        if sql.startswith("SELECT"):
            name = re.findall(r"FROM (\w+)", sql)[0]
            where = None
            if "WHERE" in sql:
                col, val = re.findall(r"WHERE (\w+) = (.+)", sql)[0]
                where = (col, val.strip("'"))
            return self.tables[name].select(where)

        # UPDATE
        if sql.startswith("UPDATE"):
            name = re.findall(r"UPDATE (\w+)", sql)[0]
            set_part = re.findall(r"SET (.*) WHERE", sql)[0]
            where_col, where_val = re.findall(r"WHERE (\w+) = (.+)", sql)[0]

            updates = {}
            for pair in set_part.split(","):
                k, v = pair.split("=")
                updates[k.strip()] = v.strip().strip("'")

            return self.tables[name].update((where_col, where_val.strip("'")), updates)

        # DELETE
        if sql.startswith("DELETE"):
            name = re.findall(r"FROM (\w+)", sql)[0]
            col, val = re.findall(r"WHERE (\w+) = (.+)", sql)[0]
            return self.tables[name].delete((col, val.strip("'")))

        return "Unsupported SQL"


def repl():
    db = Database()
    print("MiniRDBMS REPL. Type 'exit' to quit.")
    while True:
        cmd = input("sql> ")
        if cmd == "exit":
            break
        try:
            print(db.execute(cmd))
        except Exception as e:
            print("Error:", e)


if __name__ == "__main__":
    repl()
