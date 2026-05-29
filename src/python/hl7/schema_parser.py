"""
HL7 v2.x Schema Parser
实现 HL7 v2.x 消息的 Schema 解析器，将段（segment）和字段（field）定义解析为结构化对象。
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
import json
import re


@dataclass
class FieldDef:
    """表示单个字段的定义"""
    position: int  # 字段位置（从 1 开始，MSH.1 是分隔符，MSH.2 是字段编码）
    name: str  # 字段名称
    data_type: str  # 数据类型（如 ST、NM、CX、CE 等）
    length: int  # 最大长度
    required: bool  # 是否必填
    cardinality_min: int = 0  # 最小出现次数
    cardinality_max: int = 1  # 最大出现次数（-1 表示无限）
    enum_values: List[str] = field(default_factory=list)  # 枚举值列表

    def is_repeatable(self) -> bool:
        return self.cardinality_max == -1 or self.cardinality_max > 1


@dataclass
class SegmentDef:
    """表示单个段的定义"""
    name: str  # 段名称（如 PID、MSH、OBX）
    description: str = ""  # 段描述
    fields: List[FieldDef] = field(default_factory=list)  # 字段列表

    def get_field(self, position: int) -> Optional[FieldDef]:
        """根据位置获取字段定义"""
        for f in self.fields:
            if f.position == position:
                return f
        return None

    def get_required_fields(self) -> List[FieldDef]:
        """获取所有必填字段"""
        return [f for f in self.fields if f.required]


class HL7SchemaParser:
    """HL7 v2.x Schema 解析器"""

    # HL7 v2.x 常用数据类型
    COMMON_DATA_TYPES = {
        'ST': ('String', 200),  # String
        'NM': ('Numeric', 16),  # Numeric
        'ID': ('Coded', 20),  # Coded Value
        'IS': ('Coded', 20),  # Coded Value (user-defined)
        'SI': ('Sequence ID', 4),  # Sequence ID
        'CX': ('Extended Composite ID', 250),  # Extended Composite ID
        'CE': ('Coded Element', 250),  # Coded Element
        'CW': ('Composite ID with Check Digit', 250),
        'CM': ('Composite', 250),  # Composite
        'TS': ('Time Stamp', 26),  # Time Stamp (YYYYMMDDHHMMSS)
        'DT': ('Date', 8),  # Date (YYYYMMDD)
        'TM': ('Time', 16),  # Time (HHMMSS)
        'FT': ('Formated Text', 65536),  # Formatted Text
        'FT': ('Text Data', 65536),  # Text Data
        'TX': ('Text Data', 65536),  # Text Data
        'VB': ('Visit Data', 250),  # Visit Data
        'PT': ('Patient Class', 1),  # Patient Class
        'FC': ('Financial Class', 250),  # Financial Class
        'PN': ('Person Name', 250),  # Person Name
        'AN': ('Academic Name', 250),  # Academic Name
        'AD': ('Address', 250),  # Address
        'TN': ('Telephone Number', 250),  # Telephone Number
        'LD': ('Location ID', 250),  # Location ID
        'LA1': ('Location with Address 1', 250),  # Location with Address 1
        'LA2': ('Location with Address and Type', 250),
        'DR': ('Date/Time Range', 26),  # Date/Time Range
        'DLT': ('Delta', 26),  # Delta
        'EL1': ('Location ID', 250),  # Encoded Location ID
        'FC': ('Financial Class', 250),  # Financial Class
        'HD': ('Hierarchic Designator', 250),  # Hierarchic Designator
        'MA': ('Multiplexed Array', 65536),  # Multiplexed Array
        'PL': ('Person Location', 250),  # Person Location
        'PPN': ('Performing Person Name', 250),  # Performing Person Name
        'FN': ('Family Name', 250),  # Family Name
        'SN': ('Structured Name', 250),  # Structured Name
        'XPN': ('Extended Person Name', 250),  # Extended Person Name
        'XAD': ('Extended Address', 250),  # Extended Address
        'XTN': ('Extended Telecommunication Number', 250),  # Extended Telecommunication Number
        'CD': ('Channel Definition', 250),  # Channel Definition
        'CS': ('Coded Security', 250),  # Coded Security
        'HD': ('Hierarchic Designator', 250),  # Hierarchic Designator
        'JID': ('Job ID', 250),  # Job ID
        'MC': ('Message Type', 250),  # Message Type
        'MSG': ('Message Type', 250),  # Message Type
        'SCV': ('Scheduling Class Value', 250),  # Scheduling Value
        'VR': ('Value Range', 250),  # Value Range
        'SPS': ('Specimen', 250),  # Specimen
        'TQ': ('Timing Quantity', 250),  # Timing Quantity
        'CQ': ('Composite Quantity', 250),  # Composite Quantity
        'CP': ('Composite Price', 250),  # Composite Price
        'MOC': ('Money and Charge Code', 250),  # Money and Charge Code
        'CNN': ('Clinical Order Number', 250),  # Clinical Order Number
        'DIN': ('Date and Institution', 250),  # Date and Institution
        'OCD': ('Occurrence Code and Date', 250),  # Occurrence Code and Date
        'RCD': ('Row Column Definition', 250),  # Row Column Definition
        'OCM': ('Response Code', 250),  # Response Code
        'PLN': ('Person Location', 250),  # Person Location
        'XCN': ('Extended Composite ID Number', 250),  # Extended Composite ID Number
        'XON': ('Extended Organization Name', 250),  # Extended Organization Name
        'XRE': ('Organization Location', 250),  # Organization Location
    }

    # HL7 v2.x 内置段定义
    BUILTIN_SEGMENTS = {
        'MSH': {
            'name': 'MSH',
            'description': 'Message Header',
            'fields': [
                FieldDef(position=1, name='FieldSeparator', data_type='ST', length=1, required=True),
                FieldDef(position=2, name='EncodingCharacters', data_type='ST', length=4, required=True),
                FieldDef(position=3, name='SendingApplication', data_type='HD', length=250, required=False),
                FieldDef(position=4, name='SendingFacility', data_type='HD', length=250, required=False),
                FieldDef(position=5, name='ReceivingApplication', data_type='HD', length=250, required=False),
                FieldDef(position=6, name='ReceivingFacility', data_type='HD', length=250, required=False),
                FieldDef(position=7, name='DateTimeOfMessage', data_type='TS', length=26, required=False),
                FieldDef(position=8, name='Security', data_type='ST', length=40, required=False),
                FieldDef(position=9, name='MessageType', data_type='MSG', length=250, required=True),
                FieldDef(position=10, name='MessageControlID', data_type='ST', length=250, required=True),
                FieldDef(position=11, name='ProcessingID', data_type='PT', length=1, required=True),
                FieldDef(position=12, name='VersionID', data_type='VID', length=250, required=True),
                FieldDef(position=13, name='SequenceNumber', data_type='NM', length=15, required=False),
                FieldDef(position=14, name='ContinuationPointer', data_type='ST', length=180, required=False),
                FieldDef(position=15, name='AcceptAcknowledgmentType', data_type='ID', length=2, required=False),
                FieldDef(position=16, name='ExpectedAcknowledgmentType', data_type='ID', length=2, required=False),
                FieldDef(position=17, name='Priority', data_type='ID', length=2, required=False),
                FieldDef(position=18, name='ApplicationAcknowledgmentType', data_type='ID', length=2, required=False),
                FieldDef(position=19, name='CountryCode', data_type='ID', length=3, required=False),
                FieldDef(position=20, name='CharacterSet', data_type='ID', length=6, required=False),
                FieldDef(position=21, name='PrincipalLanguageOfMessage', data_type='CE', length=250, required=False),
                FieldDef(position=22, name='MessageProfileIdentifier', data_type='CE', length=250, required=False),
                FieldDef(position=23, name='PrincipalLanguageOfMessage', data_type='CE', length=250, required=False),
                FieldDef(position=24, name='AlternateCharacterSetHandlingScheme', data_type='ID', length=250, required=False),
            ]
        },
        'PID': {
            'name': 'PID',
            'description': 'Patient Identification',
            'fields': [
                FieldDef(position=1, name='SetIDPID', data_type='SI', length=4, required=False),
                FieldDef(position=2, name='PatientID', data_type='CX', length=250, required=False),
                FieldDef(position=3, name='PatientIdentifierList', data_type='CX', length=250, required=True, cardinality_max=-1),
                FieldDef(position=4, name='AlternatePatientID', data_type='CX', length=250, required=False, cardinality_max=-1),
                FieldDef(position=5, name='PatientName', data_type='XPN', length=250, required=True, cardinality_max=-1),
                FieldDef(position=6, name='MotherSMaidenName', data_type='XPN', length=250, required=False),
                FieldDef(position=7, name='DateOfBirth', data_type='TS', length=26, required=False),
                FieldDef(position=8, name='AdministrativeSex', data_type='ID', length=1, required=False, enum_values=['M', 'F', 'O', 'U', 'A', 'N']),
                FieldDef(position=9, name='PatientAlias', data_type='XPN', length=250, required=False),
                FieldDef(position=10, name='Race', data_type='CE', length=250, required=False),
                FieldDef(position=11, name='PatientAddress', data_type='XAD', length=250, required=False, cardinality_max=-1),
                FieldDef(position=12, name='CountyCode', data_type='ID', length=4, required=False),
                FieldDef(position=13, name='PhoneNumberHome', data_type='XTN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=14, name='PhoneNumberBusiness', data_type='XTN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=15, name='PrimaryLanguage', data_type='CE', length=250, required=False),
                FieldDef(position=16, name='MaritalStatus', data_type='CE', length=250, required=False),
                FieldDef(position=17, name='Religion', data_type='CE', length=250, required=False),
                FieldDef(position=18, name='PatientAccountNumber', data_type='CX', length=250, required=False),
                FieldDef(position=19, name='SSNNumber', data_type='ST', length=16, required=False),
                FieldDef(position=20, name='DriverLicenseNumber', data_type='DLN', length=250, required=False),
                FieldDef(position=21, name='MotherIdentifier', data_type='CX', length=250, required=False),
                FieldDef(position=22, name='EthnicGroup', data_type='CE', length=250, required=False),
                FieldDef(position=23, name='BirthPlace', data_type='ST', length=250, required=False),
                FieldDef(position=24, name='MultipleBirthIndicator', data_type='ID', length=1, required=False),
                FieldDef(position=25, name='BirthOrder', data_type='NM', length=2, required=False),
                FieldDef(position=26, name='Citizenship', data_type='CE', length=250, required=False),
                FieldDef(position=27, name='VeteransMilitaryStatus', data_type='CE', length=250, required=False),
                FieldDef(position=28, name='Nationality', data_type='CE', length=250, required=False),
                FieldDef(position=29, name='PatientDeathDateAndTime', data_type='TS', length=26, required=False),
                FieldDef(position=30, name='PatientDeathIndicator', data_type='ID', length=1, required=False),
                FieldDef(position=31, name='IdentityUnknownIndicator', data_type='ID', length=1, required=False),
                FieldDef(position=32, name='LastUpdateDateTime', data_type='TS', length=26, required=False),
                FieldDef(position=33, name='LastUpdateFacility', data_type='HD', length=250, required=False),
                FieldDef(position=34, name='SpeciesCode', data_type='CE', length=250, required=False),
                FieldDef(position=35, name='SpeciesDescriptionCode', data_type='CE', length=250, required=False),
                FieldDef(position=36, name='BreedAnimalCode', data_type='CE', length=250, required=False),
                FieldDef(position=37, name='Strain', data_type='ST', length=80, required=False),
                FieldDef(position=38, name='ProductionClassCode', data_type='CE', length=250, required=False),
                FieldDef(position=39, name='TribalCitizenship', data_type='CE', length=250, required=False, cardinality_max=-1),
            ]
        },
        'PV1': {
            'name': 'PV1',
            'description': 'Patient Visit',
            'fields': [
                FieldDef(position=1, name='SetIDPV1', data_type='SI', length=4, required=False),
                FieldDef(position=2, name='PatientClass', data_type='ID', length=1, required=True, enum_values=['E', 'I', 'O', 'P', 'R', 'B']),
                FieldDef(position=3, name='AssignedPatientLocation', data_type='PL', length=250, required=False),
                FieldDef(position=4, name='AdmissionType', data_type='ID', length=2, required=False),
                FieldDef(position=5, name='PreadmitNumber', data_type='CX', length=250, required=False),
                FieldDef(position=6, name='PriorPatientLocation', data_type='PL', length=250, required=False),
                FieldDef(position=7, name='AttendingDoctor', data_type='XCN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=8, name='ReferringDoctor', data_type='XCN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=9, name='ConsultingDoctor', data_type='XCN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=10, name='HospitalService', data_type='PL', length=250, required=False),
                FieldDef(position=11, name='TemporaryLocation', data_type='PL', length=250, required=False),
                FieldDef(position=12, name='PreadmitTestIndicator', data_type='ID', length=2, required=False),
                FieldDef(position=13, name='ReAdmissionIndicator', data_type='ID', length=2, required=False),
                FieldDef(position=14, name='AdmitSource', data_type='ID', length=3, required=False),
                FieldDef(position=15, name='AmbulatoryStatus', data_type='IS', length=2, required=False),
                FieldDef(position=16, name='VIPIndicator', data_type='ID', length=2, required=False),
                FieldDef(position=17, name='AdmittingDoctor', data_type='XCN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=18, name='PatientType', data_type='ID', length=2, required=False),
                FieldDef(position=19, name='PreAdmissionNumber', data_type='CX', length=250, required=False),
                FieldDef(position=20, name='VisitNumber', data_type='CX', length=250, required=False),
                FieldDef(position=21, name='Facility', data_type='HD', length=250, required=False),
                FieldDef(position=22, name='FinancialStatus', data_type='FC', length=250, required=False),
                FieldDef(position=23, name='ChargePriceIndicator', data_type='IS', length=2, required=False),
                FieldDef(position=24, name='PreAdmissionIndicator', data_type='ID', length=2, required=False),
                FieldDef(position=25, name='SpecialCoverage', data_type='IS', length=2, required=False),
                FieldDef(position=26, name='StillPatient', data_type='ID', length=1, required=False),
                FieldDef(position=27, name='VisitDescription', data_type='ST', length=250, required=False),
                FieldDef(position=28, name='SignatureStatus', data_type='ID', length=1, required=False),
                FieldDef(position=29, name='BedStatus', data_type='IS', length=1, required=False),
                FieldDef(position=30, name='Careservice', data_type='CE', length=250, required=False),
                FieldDef(position=31, name='PendingLocation', data_type='PL', length=250, required=False),
                FieldDef(position=32, name='PriorBedStatus', data_type='IS', length=1, required=False),
                FieldDef(position=33, name='AdmitDateTime', data_type='TS', length=26, required=False),
                FieldDef(position=34, name='DischargeDateTime', data_type='TS', length=26, required=False),
                FieldDef(position=35, name='CurrentPatientBalance', data_type='NM', length=12, required=False),
                FieldDef(position=36, name='TotalCharges', data_type='NM', length=12, required=False),
                FieldDef(position=37, name='TotalAdjustments', data_type='NM', length=12, required=False),
                FieldDef(position=38, name='TotalPayments', data_type='NM', length=12, required=False),
                FieldDef(position=39, name='VisitLength', data_type='NK', length=6, required=False),
                FieldDef(position=40, name='PendingLocation', data_type='PL', length=250, required=False),
                FieldDef(position=41, name='PriorPatientLocation', data_type='PL', length=250, required=False),
                FieldDef(position=42, name='AccommodationCode', data_type='IS', length=2, required=False),
                FieldDef(position=43, name='ServiceProviderCode', data_type='IS', length=3, required=False),
                FieldDef(position=44, name='InpatientDate', data_type='DT', length=8, required=False),
                FieldDef(position=45, name='DischargeDate', data_type='DT', length=8, required=False),
            ]
        },
        'OBX': {
            'name': 'OBX',
            'description': 'Observation/Result',
            'fields': [
                FieldDef(position=1, name='SetIDOBX', data_type='SI', length=4, required=False),
                FieldDef(position=2, name='ValueType', data_type='ID', length=2, required=False, enum_values=['ST', 'NM', 'AN', 'AD', 'TF', 'CF', 'CE', 'CP', 'DL', 'DT', 'FT', 'TM', 'TN', 'TT', 'SN', 'NR', 'NM']),
                FieldDef(position=3, name='ObservationIdentifier', data_type='CE', length=250, required=True),
                FieldDef(position=4, name='ObservationSubID', data_type='ST', length=20, required=False),
                FieldDef(position=5, name='ObservationValue', data_type='ST', length=65536, required=False),  # 数据类型取决于 ValueType
                FieldDef(position=6, name='Units', data_type='CE', length=250, required=False),
                FieldDef(position=7, name='ReferenceRange', data_type='ST', length=250, required=False),
                FieldDef(position=8, name='AbnormalFlags', data_type='ID', length=5, required=False),
                FieldDef(position=9, name='Probability', data_type='NM', length=5, required=False),
                FieldDef(position=10, name='NatureOfAbnormalTest', data_type='ID', length=2, required=False),
                FieldDef(position=11, name='ObservationResultStatus', data_type='ID', length=1, required=True, enum_values=['F', 'C', 'P', 'X', 'U', 'W', 'N', 'A', 'AA', 'HH', '<', '>', 'D', 'I', 'O', 'R', 'S']),
                FieldDef(position=12, name='EffectiveDateOfReferenceRange', data_type='TS', length=26, required=False),
                FieldDef(position=13, name='UserDefinedAccessChecks', data_type='ST', length=20, required=False),
                FieldDef(position=14, name='DateTimeOfTheObservation', data_type='TS', length=26, required=False),
                FieldDef(position=15, name='ProducerID', data_type='CE', length=250, required=False),
                FieldDef(position=16, name='ResponsibleObserver', data_type='XCN', length=250, required=False),
                FieldDef(position=17, name='ObservationMethod', data_type='CE', length=250, required=False),
                FieldDef(position=18, name='EquipmentIdentifier', data_type='EI', length=250, required=False),
                FieldDef(position=19, name='DateTimeOfTheAnalysis', data_type='TS', length=26, required=False),
                FieldDef(position=20, name='ObservationSite', data_type='CE', length=250, required=False),
                FieldDef(position=21, name='ObservationIdentifier', data_type='CE', length=250, required=False),
                FieldDef(position=22, name='ConfidenceInterval', data_type='NR', length=10, required=False),
                FieldDef(position=23, name='DeleteObservationFlag', data_type='ID', length=1, required=False),
                FieldDef(position=24, name='ObservationSubType', data_type='ST', length=20, required=False),
                FieldDef(position=25, name='ObservationValue', data_type='SN', length=40, required=False),
                FieldDef(position=26, name='DataAbsenceReason', data_type='CE', length=250, required=False),
            ]
        },
        'ORC': {
            'name': 'ORC',
            'description': 'Common Order',
            'fields': [
                FieldDef(position=1, name='OrderControl', data_type='ID', length=2, required=True, enum_values=['AF', 'CA', 'CH', 'CN', 'DC', 'DE', 'DF', 'DR', 'FU', 'HD', 'HR', 'LI', 'NA', 'NW', 'OC', 'OD', 'OE', 'OH', 'OK', 'OR', 'PA', 'PR', 'PY', 'RE', 'RL', 'RO', 'RP', 'RQ', 'RR', 'SA', 'SN', 'SR', 'SS', 'TM', 'UC', 'UF', 'UH', 'UM', 'UN', 'UR', 'UX']),
                FieldDef(position=2, name='PlacerOrderNumber', data_type='EI', length=250, required=False),
                FieldDef(position=3, name='FillerOrderNumber', data_type='EI', length=250, required=False),
                FieldDef(position=4, name='PlacerGroupNumber', data_type='EI', length=250, required=False),
                FieldDef(position=5, name='OrderStatus', data_type='ID', length=2, required=False),
                FieldDef(position=6, name='ResponseFlag', data_type='ID', length=1, required=False),
                FieldDef(position=7, name='QuantityTiming', data_type='TQ', length=250, required=False),
                FieldDef(position=8, name='ParentOrder', data_type='EIP', length=250, required=False),
                FieldDef(position=9, name='DateTimeOfTransaction', data_type='TS', length=26, required=False),
                FieldDef(position=10, name='EnteredBy', data_type='XCN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=11, name='VerifiedBy', data_type='XCN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=12, name='OrderingProvider', data_type='XCN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=13, name='EntererLocation', data_type='PL', length=250, required=False),
                FieldDef(position=14, name='CallBackPhoneNumber', data_type='XTN', length=250, required=False),
                FieldDef(position=15, name='OrderEffectiveDateTime', data_type='TS', length=26, required=False),
                FieldDef(position=16, name='OrderControlCodeReason', data_type='CE', length=250, required=False),
                FieldDef(position=17, name='EnteringOrganization', data_type='CE', length=250, required=False),
                FieldDef(position=18, name='EnteringDevice', data_type='CE', length=250, required=False),
                FieldDef(position=19, name='ActionBy', data_type='XCN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=20, name='AdvancedBeneficiaryNoticeCode', data_type='CE', length=250, required=False),
                FieldDef(position=21, name='OrderingFacilityName', data_type='XON', length=250, required=False),
                FieldDef(position=22, name='OrderingFacilityAddress', data_type='XAD', length=250, required=False),
                FieldDef(position=23, name='OrderingFacilityPhoneNumber', data_type='XTN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=24, name='OrderingProviderAddress', data_type='XAD', length=250, required=False),
                FieldDef(position=25, name='ArchivalLocation', data_type='HD', length=250, required=False),
                FieldDef(position=26, name='OrderStatusModifier', data_type='CE', length=250, required=False),
                FieldDef(position=27, name='AdvancedBeneficiaryNoticeCode', data_type='CE', length=250, required=False),
            ]
        },
        'OBR': {
            'name': 'OBR',
            'description': 'Observation Request',
            'fields': [
                FieldDef(position=1, name='SetIDOBR', data_type='SI', length=4, required=False),
                FieldDef(position=2, name='PlacerOrderNumber', data_type='EI', length=250, required=False),
                FieldDef(position=3, name='FillerOrderNumber', data_type='EI', length=250, required=False),
                FieldDef(position=4, name='UniversalServiceID', data_type='CE', length=250, required=True),
                FieldDef(position=5, name='Priority', data_type='ID', length=2, required=False),
                FieldDef(position=6, name='RequestedDateTime', data_type='TS', length=26, required=False),
                FieldDef(position=7, name='ObservationDateTime', data_type='TS', length=26, required=False),
                FieldDef(position=8, name='ObservationEndDateTime', data_type='TS', length=26, required=False),
                FieldDef(position=9, name='CollectionVolume', data_type='CQ', length=20, required=False),
                FieldDef(position=10, name='CollectorIdentifier', data_type='XCN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=11, name='SpecimenActionCode', data_type='ID', length=1, required=False, enum_values=['A', 'G', 'L', 'O', 'P', 'R']),
                FieldDef(position=12, name='DangerCode', data_type='CE', length=250, required=False),
                FieldDef(position=13, name='RelevantClinicalInfo', data_type='ST', length=250, required=False),
                FieldDef(position=14, name='SpecimenReceivedDateTime', data_type='TS', length=26, required=False),
                FieldDef(position=15, name='SpecimenSource', data_type='CM', length=250, required=False),
                FieldDef(position=16, name='OrderingProvider', data_type='XCN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=17, name='OrderCallBackPhoneNumber', data_type='XTN', length=250, required=False),
                FieldDef(position=18, name='PlacerField1', data_type='ST', length=250, required=False),
                FieldDef(position=19, name='PlacerField2', data_type='ST', length=250, required=False),
                FieldDef(position=20, name='FillerField1', data_type='ST', length=250, required=False),
                FieldDef(position=21, name='FillerField2', data_type='ST', length=250, required=False),
                FieldDef(position=22, name='ResultsRptStatusChngDateTime', data_type='TS', length=26, required=False),
                FieldDef(position=23, name='ChargeToPractice', data_type='CM', length=250, required=False),
                FieldDef(position=24, name='DiagnosticServSectID', data_type='ID', length=1, required=False),
                FieldDef(position=25, name='ResultStatus', data_type='ID', length=1, required=False),
                FieldDef(position=26, name='ParentResult', data_type='PRL', length=250, required=False),
                FieldDef(position=27, name='QuantityTiming', data_type='TQ', length=250, required=False),
                FieldDef(position=28, name='ResultCopiesTo', data_type='XCN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=29, name='Parent', data_type='EIP', length=250, required=False),
                FieldDef(position=30, name='TransportationMode', data_type='ID', length=1, required=False),
                FieldDef(position=31, name='ReasonForStudy', data_type='CE', length=250, required=False, cardinality_max=-1),
                FieldDef(position=32, name='PrincipalResultInterpreter', data_type='NDL', length=250, required=False),
                FieldDef(position=33, name='AssistantResultInterpreter', data_type='NDL', length=250, required=False),
                FieldDef(position=34, name='Technician', data_type='NDL', length=250, required=False, cardinality_max=-1),
                FieldDef(position=35, name='Transcriptionist', data_type='NDL', length=250, required=False, cardinality_max=-1),
                FieldDef(position=36, name='ScheduledDateTime', data_type='TS', length=26, required=False),
                FieldDef(position=37, name='LatestDateTime', data_type='TS', length=26, required=False),
                FieldDef(position=38, name='固有 Component ID', data_type='ID', length=250, required=False),
                FieldDef(position=39, name='ReportingDelay', data_type='ID', length=1, required=False),
                FieldDef(position=40, name='ResultManagement', data_type='ID', length=2, required=False),
                FieldDef(position=41, name='ParentResult Observation', data_type='CE', length=250, required=False),
                FieldDef(position=42, name='ObservationGroup', data_type='CE', length=250, required=False),
                FieldDef(position=43, name='ObservationSubGroup', data_type='CE', length=250, required=False),
                FieldDef(position=44, name='CoordinationOfContent', data_type='CE', length=250, required=False, cardinality_max=-1),
                FieldDef(position=45, name='Authorization', data_type='CE', length=250, required=False),
                FieldDef(position=46, name='Code', data_type='CE', length=250, required=False),
            ]
        },
        'NK1': {
            'name': 'NK1',
            'description': 'Next of Kin / Associated Parties',
            'fields': [
                FieldDef(position=1, name='SetIDNK1', data_type='SI', length=4, required=False),
                FieldDef(position=2, name='Name', data_type='XPN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=3, name='Relationship', data_type='CE', length=250, required=False, cardinality_max=-1),
                FieldDef(position=4, name='Address', data_type='XAD', length=250, required=False, cardinality_max=-1),
                FieldDef(position=5, name='PhoneNumber', data_type='XTN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=6, name='BusinessPhoneNumber', data_type='XTN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=7, name='ContactRole', data_type='CE', length=250, required=False),
                FieldDef(position=8, name='StartDate', data_type='DT', length=8, required=False),
                FieldDef(position=9, name='EndDate', data_type='DT', length=8, required=False),
                FieldDef(position=10, name='NextOfKinAffiliation', data_type='CE', length=250, required=False),
                FieldDef(position=11, name='JobTitle', data_type='ST', length=250, required=False),
                FieldDef(position=12, name='JobFunctionCode', data_type='ST', length=250, required=False),
                FieldDef(position=13, name='EmployeeNumber', data_type='CX', length=250, required=False),
                FieldDef(position=14, name='OrganizationName', data_type='XON', length=250, required=False, cardinality_max=-1),
                FieldDef(position=15, name='MaritalStatus', data_type='CE', length=250, required=False),
                FieldDef(position=16, name='AdministrativeSex', data_type='ID', length=1, required=False),
                FieldDef(position=17, name='DateOfBirth', data_type='TS', length=26, required=False),
                FieldDef(position=18, name='LivingDependency', data_type='IS', length=2, required=False),
                FieldDef(position=19, name='AmbulatoryStatus', data_type='IS', length=2, required=False),
                FieldDef(position=20, name='Citizenship', data_type='CE', length=250, required=False),
                FieldDef(position=21, name='PrimaryLanguage', data_type='CE', length=250, required=False),
                FieldDef(position=22, name='LivingArrangement', data_type='IS', length=2, required=False),
                FieldDef(position=23, name='PublicityIndicator', data_type='CE', length=250, required=False),
                FieldDef(position=24, name='ProtectionIndicator', data_type='ID', length=1, required=False),
                FieldDef(position=25, name='BirthPlace', data_type='ST', length=250, required=False),
                FieldDef(position=26, name='VIPIndicator', data_type='ID', length=1, required=False),
            ]
        },
        'AL1': {
            'name': 'AL1',
            'description': 'Patient Allergy Information',
            'fields': [
                FieldDef(position=1, name='SetIDAL1', data_type='SI', length=4, required=False),
                FieldDef(position=2, name='AllergyType', data_type='CE', length=250, required=False, enum_values=['DA', 'FA', 'NKA', 'PA']),
                FieldDef(position=3, name='AllergyCodeMnemonicCode', data_type='CE', length=250, required=False),
                FieldDef(position=4, name='AllergyDescription', data_type='ST', length=250, required=True),
                FieldDef(position=5, name='AllergySeverity', data_type='CE', length=250, required=False, enum_values=['M', 'N', 'S']),
                FieldDef(position=6, name='AllergyReaction', data_type='ST', length=250, required=False),
                FieldDef(position=7, name='IdentificationDate', data_type='TS', length=26, required=False),
            ]
        },
        'DG1': {
            'name': 'DG1',
            'description': 'Diagnosis',
            'fields': [
                FieldDef(position=1, name='SetIDDG1', data_type='SI', length=4, required=False),
                FieldDef(position=2, name='DiagnosisCodingMethod', data_type='ID', length=5, required=False),
                FieldDef(position=3, name='DiagnosisCode', data_type='CE', length=250, required=False),
                FieldDef(position=4, name='DiagnosisDescription', data_type='ST', length=250, required=False),
                FieldDef(position=5, name='DiagnosisDateTime', data_type='TS', length=26, required=False),
                FieldDef(position=6, name='DiagnosisType', data_type='ID', length=2, required=False, enum_values=['A', 'W', 'F']),
                FieldDef(position=7, name='MajorDiagnosticCategory', data_type='CE', length=250, required=False),
                FieldDef(position=8, name='DiagnosticRelatedGroup', data_type='CE', length=250, required=False),
                FieldDef(position=9, name='DRGApprovalIndicator', data_type='ID', length=1, required=False),
                FieldDef(position=10, name='DRGGrouperReviewCode', data_type='CE', length=250, required=False),
                FieldDef(position=11, name='OutlierType', data_type='CE', length=250, required=False),
                FieldDef(position=12, name='OutlierDays', data_type='NM', length=3, required=False),
                FieldDef(position=13, name='OutlierCost', data_type='CP', length=250, required=False),
                FieldDef(position=14, name='GrouperReview', data_type='CE', length=250, required=False),
                FieldDef(position=15, name='DiagnosisType', data_type='ID', length=1, required=False),
                FieldDef(position=16, name='DiagnosisPriority', data_type='NM', length=2, required=False),
                FieldDef(position=17, name='DiagnosingClinician', data_type='XCN', length=250, required=False, cardinality_max=-1),
                FieldDef(position=18, name='DiagnosisClassification', data_type='ID', length=3, required=False),
                FieldDef(position=19, name='ConfidentialIndicator', data_type='ID', length=1, required=False),
                FieldDef(position=20, name='AttestationDate', data_type='TS', length=26, required=False),
            ]
        },
    }

    def __init__(self):
        self.segments: Dict[str, SegmentDef] = {}
        self._load_builtin_segments()

    def _load_builtin_segments(self):
        """加载内置段定义"""
        for seg_name, seg_data in self.BUILTIN_SEGMENTS.items():
            fields = []
            for f in seg_data['fields']:
                fields.append(FieldDef(
                    position=f.position,
                    name=f.name,
                    data_type=f.data_type,
                    length=f.length,
                    required=f.required,
                    cardinality_min=f.cardinality_min,
                    cardinality_max=f.cardinality_max,
                    enum_values=f.enum_values
                ))
            self.segments[seg_name] = SegmentDef(
                name=seg_data['name'],
                description=seg_data['description'],
                fields=fields
            )

    def get_segment(self, name: str) -> Optional[SegmentDef]:
        """获取段定义"""
        return self.segments.get(name.upper())

    def get_all_segments(self) -> List[SegmentDef]:
        """获取所有已加载的段定义"""
        return list(self.segments.values())

    def load_segment_from_json(self, json_data: Dict[str, Any]) -> SegmentDef:
        """从 JSON 数据加载段定义"""
        fields = []
        for f in json_data.get('fields', []):
            fields.append(FieldDef(
                position=f['position'],
                name=f['name'],
                data_type=f.get('data_type', 'ST'),
                length=f.get('length', 250),
                required=f.get('required', False),
                cardinality_min=f.get('cardinality_min', 0),
                cardinality_max=f.get('cardinality_max', 1),
                enum_values=f.get('enum_values', [])
            ))
        segment = SegmentDef(
            name=json_data['name'],
            description=json_data.get('description', ''),
            fields=fields
        )
        self.segments[segment.name.upper()] = segment
        return segment

    def load_segment_from_file(self, file_path: str) -> SegmentDef:
        """从 JSON 文件加载段定义"""
        with open(file_path, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        return self.load_segment_from_json(json_data)

    def validate_message(self, message_segments: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        验证 HL7 消息片段
        message_segments: List of dicts with keys 'name' and 'fields'
        返回验证结果
        """
        errors = []
        warnings = []

        for seg_data in message_segments:
            seg_name = seg_data.get('name', '').upper()
            seg_def = self.get_segment(seg_name)

            if not seg_def:
                warnings.append(f"未知段: {seg_name}")
                continue

            # 检查必填字段
            for field_def in seg_def.get_required_fields():
                field_value = seg_data.get('fields', {}).get(field_def.position)
                if not field_value:
                    errors.append(
                        f"段 {seg_name} 的必填字段 {field_def.position} ({field_def.name}) 缺失"
                    )

            # 检查字段长度
            for field_def in seg_def.fields:
                field_value = seg_data.get('fields', {}).get(field_def.position)
                if field_value and len(str(field_value)) > field_def.length:
                    warnings.append(
                        f"段 {seg_name} 的字段 {field_def.position} ({field_def.name}) "
                        f"长度 {len(str(field_value))} 超过定义的最大长度 {field_def.length}"
                    )

            # 检查枚举值
            for field_def in seg_def.fields:
                if field_def.enum_values:
                    field_value = seg_data.get('fields', {}).get(field_def.position)
                    if field_value and field_value not in field_def.enum_values:
                        warnings.append(
                            f"段 {seg_name} 的字段 {field_def.position} ({field_def.name}) "
                            f"值 '{field_value}' 不在定义的枚举值范围内"
                        )

        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }

    @staticmethod
    def parse_hl7_message(message_text: str) -> List[Dict[str, Any]]:
        """
        解析 HL7 消息文本为结构化数据
        返回段列表
        """
        segments = []
        lines = message_text.strip().split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 分割段
            if '|' in line:
                seg_name = line.split('|')[0]
            else:
                continue

            fields = {}
            field_parts = line.split('|')

            for i, part in enumerate(field_parts):
                position = i + 1  # HL7 字段位置从 1 开始
                fields[position] = part

            segments.append({
                'name': seg_name,
                'fields': fields
            })

        return segments

    def get_data_type_info(self, data_type: str) -> Dict[str, Any]:
        """获取数据类型信息"""
        if data_type in self.COMMON_DATA_TYPES:
            return {
                'name': self.COMMON_DATA_TYPES[data_type][0],
                'max_length': self.COMMON_DATA_TYPES[data_type][1]
            }
        return {'name': 'Unknown', 'max_length': 250}


if __name__ == '__main__':
    # 测试代码
    parser = HL7SchemaParser()

    # 获取 MSH 段定义
    msh = parser.get_segment('MSH')
    print(f"MSH 段: {msh.name}")
    print(f"  描述: {msh.description}")
    print(f"  字段数: {len(msh.fields)}")
    for f in msh.fields[:5]:
        print(f"    {f.position}: {f.name} ({f.data_type}, len={f.length}, required={f.required})")

    # 测试消息解析
    sample_message = "MSH|^~\\&|HIS|HOST|LIS|LAB|20230501120000||ORU^R01|MSG001|P|2.5"
    parsed = HL7SchemaParser.parse_hl7_message(sample_message)
    print("\n解析示例消息:")
    for seg in parsed:
        print(f"  段: {seg['name']}")
        print(f"    字段: {seg['fields']}")