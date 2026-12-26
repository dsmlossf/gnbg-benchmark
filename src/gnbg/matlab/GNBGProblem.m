% SPDX-License-Identifier: GPL-3.0-only
% GNBG unified API; see LICENSE and NOTICE.md.
classdef GNBGProblem < handle
    % Thin MATLAB adapter. All objective calculations take place in Python.
    % X must be a row vector (1 x D) or a population matrix (N x D).
    properties (Access=private)
        Handle
    end
    properties (Dependent, SetAccess=private)
        Dimension
        Bounds
        Budget
        Used
        Remaining
    end
    methods
        function obj = GNBGProblem(version,functionID,dimension,varargin)
            p = inputParser;
            addParameter(p,'Budget',[]);
            addParameter(p,'Seed',0,@(x) isnumeric(x)&&isscalar(x)&&isfinite(x)&&x>=0&&x==fix(x));
            addParameter(p,'DynamicMode','call_boundary');
            addParameter(p,'Components',1);
            parse(p,varargin{:});
            bridge = py.importlib.import_module('gnbg.matlab_bridge');
            if strcmpi(string(version),'GNBG-GENERATED')
                if isempty(p.Results.Budget), budget = 500000; else, budget = p.Results.Budget; end
                obj.Handle = bridge.create_generated(int64(dimension),int64(p.Results.Components),int64(budget),int64(p.Results.Seed));
                return
            end
            if ischar(functionID)||isstring(functionID)
                functionID = str2double(erase(upper(string(functionID)),"F"));
            end
            validateattributes(functionID,{'numeric'},{'integer','positive','scalar'});
            validateattributes(dimension,{'numeric'},{'integer','positive','scalar'});
            budget = py.None;
            if ~isempty(p.Results.Budget)
                validateattributes(p.Results.Budget,{'numeric'},{'integer','positive','scalar'});
                budget = int64(p.Results.Budget);
            end
            obj.Handle = bridge.create(char(version),int64(functionID),int64(dimension),budget,int64(p.Results.Seed),char(p.Results.DynamicMode));
        end
        function y = evaluate(obj,X)
            validateattributes(X,{'numeric'},{'real','2d','nonempty'});
            if isvector(X) && numel(X)==obj.Dimension, X=reshape(X,1,[]); end
            if size(X,2)~=obj.Dimension
                error('GNBG:Shape','X must have D columns.');
            end
            rows=cell(size(X,1),1);
            for i=1:size(X,1)
                rows{i}=py.list(num2cell(double(X(i,:))));
            end
            values=cell(obj.Handle.evaluate(py.list(rows)));
            y=cellfun(@double,values(:));
        end
        function X=sample(obj,n)
            if nargin<2,n=1;end
            validateattributes(n,{'numeric'},{'integer','positive','scalar'});
            X=GNBGProblem.fromRows(obj.Handle.sample(int64(n)));
        end
        function v=get.Dimension(obj), v=double(obj.Handle.dimension()); end
        function v=get.Budget(obj), v=double(obj.Handle.budget()); end
        function v=get.Used(obj), v=double(obj.Handle.used()); end
        function v=get.Remaining(obj), v=double(obj.Handle.remaining()); end
        function v=get.Bounds(obj), v=GNBGProblem.fromRows(obj.Handle.bounds()); end
        function v=summary(obj), v=jsondecode(char(obj.Handle.summary_json())); end
        function saveTrace(obj,path), obj.Handle.trace(char(path)); end
    end
    methods (Static)
        function versions=listVersions()
            b=py.importlib.import_module('gnbg.matlab_bridge');
            versions=jsondecode(char(b.list_versions_json()));
        end
        function info=describe(version)
            b=py.importlib.import_module('gnbg.matlab_bridge');
            info=jsondecode(char(b.describe_json(char(version))));
        end
        function X=fromRows(value)
            rows=cell(value);
            X=zeros(numel(rows),numel(cell(rows{1})));
            for i=1:numel(rows)
                X(i,:)=reshape(cellfun(@double,cell(rows{i})),1,[]);
            end
        end
    end
end
