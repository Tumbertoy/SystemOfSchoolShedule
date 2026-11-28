import sys
import os


currentScriptDir = os.path.dirname(os.path.abspath(__file__))

dbAndMainDir = os.path.dirname(currentScriptDir)

os.chdir(dbAndMainDir)

sys.path.append(dbAndMainDir)



from src.systemOfSchoolSchedule.models.user import User
from src.systemOfSchoolSchedule.models.roleUser import RoleUser
from src.systemOfSchoolSchedule.dbConfig.connection import Session
#Библиотеки для экспорта
import csv
import json

import xml.etree.ElementTree as ET
from xml.dom import minidom
import yaml
from sqlalchemy import inspect
from sqlalchemy.orm import joinedload



def userToDict(userObj):
    if userObj is None:
        return None

    result = {
        "userId": userObj.userId,
        "login": userObj.login,
        "fullName": userObj.fullName,
        "classId": userObj.classId
    }

    state = inspect(userObj)

    if "roles" not in state.unloaded and userObj.roles:
        roleObj = userObj.roles[0] if isinstance(userObj.roles, list) else userObj.roles
        if roleObj:
            result['role'] = {
                "roleId": roleObj.roleId,
                "roleName": roleObj.roleName
            }
        else:
            result['role'] = None
    else:
        result['role'] = None

    return result



def saveToJson(data, folder, fileName="data.json"):
    filePath = os.path.join(folder, fileName)
    with open(filePath, 'w', encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)



def saveToYaml(data, folder, fileName="data.yaml"):
    filePath = os.path.join(folder, fileName)
    with open(filePath, 'w', encoding="utf-8") as f:
        yaml.dump(data, f, default_flow_style=False, allow_unicode=True)


def saveToCsv(data, folder, fileName="data.csv"):
    if not data:
        return

    filePath = os.path.join(folder, fileName)

    headers = ["userId", "login", "fullName", "classId", "roleId", "roleName"]

    with open(filePath, 'w', encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(headers)

        for user in data:
            role = user["role"]
            row = [
                user["userId"],
                user["login"],
                user["fullName"],
                user["classId"] if user["classId"] is not None else "",
                role["roleId"] if role else "",
                role["roleName"] if role else ""
            ]
            writer.writerow(row)



def saveToXml(data, folder, rootName="users_export", fileName="data.xml"):
    root = ET.Element(rootName)
    for user in data:
        userEl = ET.SubElement(root, "user")

        ET.SubElement(userEl, "userId").text = str(user["userId"])
        ET.SubElement(userEl, "login").text = str(user["login"])
        ET.SubElement(userEl, "fullName").text = str(user["fullName"])
        ET.SubElement(userEl, "classId").text = str(user["classId"]) if user["classId"] is not None else ""

        role = user["role"]
        roleEl = ET.SubElement(userEl, "role")

        if role:
            ET.SubElement(roleEl, "roleId").text = str(role["roleId"])
            ET.SubElement(roleEl, "roleName").text = str(role["roleName"])
        else:
            roleEl.text = ""

    xmlStr = ET.tostring(root, encoding="utf-8")
    parsedStr = minidom.parseString(xmlStr).toprettyxml(indent=" ")

    filePath = os.path.join(folder, fileName)
    with open(filePath, 'w', encoding="utf-8") as f:
        f.write(parsedStr)


def runExport(dbSession):
    projectRoot = os.path.dirname(os.path.dirname(dbAndMainDir))
    outputFolder = os.path.join(projectRoot, "out")
    os.makedirs(outputFolder, exist_ok=True)
    try:
        usersFromDb = dbSession.query(User).options(joinedload(User.roles)).all()
        exportedData = [userToDict(user) for user in usersFromDb]

        saveToJson(exportedData, outputFolder)
        saveToYaml(exportedData, outputFolder)
        saveToCsv(exportedData, outputFolder)
        saveToXml(exportedData, outputFolder)

        print(f"Успех! Все файлы сгенерированы и сохранены в папку '{outputFolder}/'")

    except Exception as e:
        print(f"Ошибка выполнения экспорта : {e}")

if __name__ == "__main__":
    with Session() as session:
        runExport(session)