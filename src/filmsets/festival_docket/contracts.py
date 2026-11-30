from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProgramFunnel:
    available: int
    recalled: int
    admitted: int
    shown: int
    isolated: int
    withheld: int = 0

    def verify(self):
        if self.isolated<0 or self.withheld<0 or not self.available>=self.recalled>=self.admitted>=self.shown>=0:
            raise ValueError('候选量守恒校验失败')
        if self.shown+self.withheld>self.admitted:
            raise ValueError('候选量守恒校验失败')

    @property
    def status(self):
        if self.shown:
            return '可复核'
        if not self.available:
            return '快照为空'
        if not self.recalled:
            return '未召回候选'
        if self.withheld:
            return '已看候选跳过'
        return '候选均未放行'


@dataclass(frozen=True, slots=True)
class Judgment:
    graded: dict[str,int]
    label: str

    @property
    def positives(self):
        return frozenset(key for key,grade in self.graded.items() if grade>0)
