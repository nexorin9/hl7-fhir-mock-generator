# 内置 Schema 说明

## HL7 v2.x 内置段

### MSH - Message Header

消息头段，定义消息的基本信息和处理方式。

**必需字段：**
- MSH-1: Field Separator (|)
- MSH-2: Encoding Characters (^~\&)
- MSH-9: Message Type
- MSH-10: Message Control ID
- MSH-11: Processing ID
- MSH-12: Version ID

**常用可选字段：**
- MSH-3: Sending Application
- MSH-4: Sending Facility
- MSH-5: Receiving Application
- MSH-6: Receiving Facility
- MSH-7: Date/Time of Message
- MSH-13: Sequence Number

---

### PID - Patient Identification

患者标识段，记录患者的基本身份信息。

**必需字段：**
- PID-3: Patient Identifier List
- PID-5: Patient Name

**常用可选字段：**
- PID-7: Date of Birth
- PID-8: Administrative Sex
- PID-11: Patient Address
- PID-13: Phone Number - Home
- PID-19: SSN Number

---

### PV1 - Patient Visit

患者就诊段，记录患者就诊信息。

**必需字段：**
- PV1-2: Patient Class

**常用可选字段：**
- PV1-3: Assigned Patient Location
- PV1-7: Attending Doctor
- PV1-19: Visit Number
- PV1-44: Admit Date/Time

---

### OBX - Observation/Result

观察/结果段，记录检验或观察结果。

**必需字段：**
- OBX-3: Observation Identifier
- OBX-11: Observation Result Status

**常用可选字段：**
- OBX-2: Value Type
- OBX-5: Observation Value
- OBX-6: Units
- OBX-7: Reference Range
- OBX-8: Abnormal Flags

---

### ORC - Common Order

通用医嘱段，传递医嘱信息。

**必需字段：**
- ORC-1: Order Control

**常用可选字段：**
- ORC-2: Placer Order Number
- ORC-3: Filler Order Number
- ORC-9: Date/Time of Transaction
- ORC-12: Ordering Provider

---

### OBR - Observation Request

观察请求段，传递检验请求信息。

**必需字段：**
- OBR-4: Universal Service ID

**常用可选字段：**
- OBR-2: Placer Order Number
- OBR-3: Filler Order Number
- OBR-7: Observation Date/Time
- OBR-16: Ordering Provider

---

## FHIR R4 内置资源

### Patient

患者资源，记录患者的基本信息。

**必需元素：**
- Patient.name

**常用可选元素：**
- Patient.identifier
- Patient.gender
- Patient.birthDate
- Patient.address
- Patient.telecom

---

### Observation

观察资源，记录临床观察或测量结果。

**必需元素：**
- Observation.status
- Observation.code

**常用可选元素：**
- Observation.subject (Reference to Patient)
- Observation.encounter (Reference to Encounter)
- Observation.effectiveDateTime
- Observation.value[x] (Quantity, CodeableConcept, etc.)

---

### Encounter

就诊资源，记录患者与医疗机构的互动。

**必需元素：**
- Encounter.status
- Encounter.class

**常用可选元素：**
- Encounter.subject (Reference to Patient)
- Encounter.period
- Encounter.type
- Encounter.serviceProvider

---

## 自定义 Schema

用户可以创建自定义 Schema 文件：

**HL7 段定义示例 (my_segment.json)：**

```json
{
  "name": "ZFA",
  "description": "Custom Segment",
  "fields": [
    {"position": 1, "name": "Field1", "data_type": "ST", "length": 100, "required": true},
    {"position": 2, "name": "Field2", "data_type": "NM", "length": 10, "required": false}
  ]
}
```

**FHIR Profile 示例 (my_patient.json)：**

```json
{
  "resourceType": "StructureDefinition",
  "type": "Patient",
  "name": "CustomPatient",
  "elements": [
    {"path": "Patient.id", "name": "id", "data_type": "id", "required": false},
    {"path": "Patient.name", "name": "name", "data_type": "HumanName", "required": true}
  ]
}
```