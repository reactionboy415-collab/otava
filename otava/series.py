# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, Union

from otava.analysis import GenCPList, compute_change_points


@dataclass
class Metric:
    unit: str = ""
    higher_is_better: bool = False


@dataclass
class Series:
    test_name: str
    branch: str
    time: List[int]
    metrics: Dict[str, Metric]
    data: Dict[str, List[float]]
    attributes: Dict[str, List[Any]] = field(default_factory=dict)

    def analyze(
        self,
        window_len: int = 50,
        max_pvalue: float = 0.001,
        min_magnitude: float = 0.0,
    ) -> "AnalyzedSeries":
        results = {}
        for metric_name, values in self.data.items():
            results[metric_name] = compute_change_points(
                values, window_len, max_pvalue, min_magnitude
            )

        return AnalyzedSeries(
            series=self,
            results=results,
            window_len=window_len,
            max_pvalue=max_pvalue,
            min_magnitude=min_magnitude,
        )


@dataclass
class AnalyzedSeries:
    series: Series
    results: Dict[str, Tuple[GenCPList, Optional[GenCPList]]]
    window_len: int
    max_pvalue: float
    min_magnitude: float

    def append(
        self,
        time: List[int],
        new_data: Dict[str, List[float]],
        attributes: Optional[Dict[str, List[Any]]] = None,
    ) -> "AnalyzedSeries":
        self.series.time.extend(time)
        for metric_name, values in new_data.items():
            self.series.data[metric_name].extend(values)

        if attributes:
            for attr_name, values in attributes.items():
                if attr_name not in self.series.attributes:
                    self.series.attributes[attr_name] = []
                self.series.attributes[attr_name].extend(values)

        for metric_name, values in new_data.items():
            change_points, weak_change_points = self.results[metric_name]
            self.results[metric_name] = compute_change_points(
                self.series.data[metric_name],
                self.window_len,
                self.max_pvalue,
                self.min_magnitude,
                new_data=len(values),
                old_weak_cp=weak_change_points,
            )

        return self

    def attribute_values(self, name: str) -> List[Any]:
        return self.series.attributes.get(name, [])
