# Expanded 16/5 primary experiment. Adapted from the AI-assisted Phase 5
# implementation of the team's finite-scenario formulation.
# Run from any directory: julia solve_phase5.jl nominal | historical | P75 | P90 | P95 | two_sided_P05_P95 | all
# Optional second argument "full-box" builds the explicit Cartesian scenario epigraph
# for a single box or for all four with "all-boxes full-box".
using CSV, DataFrames, JuMP, HiGHS

const INPUT_DIR = joinpath(@__DIR__, "..", "..", "MBTA_All_In_One_Validated_ScopeA_2026-11-22", "model", "inputs")
const TRAIN_DIR = joinpath(@__DIR__, "..", "inputs")
const OUTPUT_DIR = get(ENV, "MBTA_EXPANDED_SOLVER_OUTPUT", @__DIR__)
const RESULT_DIR = joinpath(OUTPUT_DIR, "results")
const LOG_DIR = joinpath(OUTPUT_DIR, "logs")
const BOX_NAMES = ["P75", "P90", "P95", "two_sided_P05_P95"]
const EXPERIMENTS = ["nominal", "historical", BOX_NAMES...]
const ADOPTED_BOXES = Dict("P75" => (0:11, 0:9), "P90" => (0:15, 0:15),
                          "P95" => (0:18, 0:18), "two_sided_P05_P95" => (-4:18, -9:18))
const TRAIN_DAYS = ["01","02","05","06","07","08","09","13","14","15","16","19","20","21","22","23"]

function load_inputs()
    incoming = CSV.read(joinpath(INPUT_DIR, "incoming.csv"), DataFrame;
                        types=Dict(:arrival_time=>String, :route_id=>String))
    outgoing = CSV.read(joinpath(INPUT_DIR, "outgoing.csv"), DataFrame;
                        types=Dict(:trip_id=>String, :departure_time=>String))
    links = CSV.read(joinpath(INPUT_DIR, "vehicle_links.csv"), DataFrame;
                     types=Dict(:predecessor_trip_id=>String, :successor_trip_id=>String))
    headways = CSV.read(joinpath(INPUT_DIR, "headway_limits.csv"), DataFrame;
                        types=Dict(:earlier_trip_id=>String, :later_trip_id=>String))
    limits = CSV.read(joinpath(INPUT_DIR, "shift_bounds_checked.csv"), DataFrame; types=Dict(:departure=>String))
    params = CSV.read(joinpath(INPUT_DIR, "model_parameters.csv"), DataFrame)
    parameter = Dict(r.parameter=>r.value for r in eachrow(params))
    @assert parameter["transfer_allowance_seconds"] == 180 && parameter["integer_shift_step_seconds"] == 60
    sort!(outgoing, :departure_sec)
    movable = findall(==(1), outgoing.is_adjustable)
    @assert (nrow(incoming), nrow(outgoing), length(movable), nrow(links), nrow(headways)) == (41,37,6,12,7)
    @assert count(==("22"), incoming.route_id) == 18 && count(==("23"), incoming.route_id) == 23
    @assert [s[1:5] for s in outgoing.departure_time[movable]] == limits.departure
    allowed = [0:0 for _ in 1:nrow(outgoing)]
    for (j, row) in zip(movable, eachrow(limits))
        @assert -5 <= row.earliest_shift_min <= 0 <= row.latest_shift_min <= 5
        allowed[j] = row.earliest_shift_min:row.latest_shift_min
    end
    departures = Int.(outgoing.departure_sec)
    # Departure order is strict even before the joint operating constraints.
    @assert all(departures[j] + 60*last(allowed[j]) < departures[j+1] + 60*first(allowed[j+1])
                for j in 1:(length(departures)-1))
    index = Dict(String(id)=>j for (j,id) in enumerate(outgoing.trip_id))
    return (; incoming, outgoing, links, headways, allowed, movable, departures, index,
            ready=Int.(incoming.arrival_sec) .+ parameter["transfer_allowance_seconds"])
end

function training_scenarios(data, name)
    rows = [(label="nominal", delta=zeros(Int,41))]
    name == "nominal" && return rows, nothing
    if name == "historical"
        historical = CSV.read(joinpath(TRAIN_DIR, "historical_training_scenarios.csv"), DataFrame)
        headers = [string("R", r.route_id, "_", replace(r.arrival_time, ":"=>"")) for r in eachrow(data.incoming)]
        @assert names(historical)[3:end] == headers
        @assert nrow(historical) == 17
        @assert String.(historical.scenario_id) == ["nominal"; ["day_2026-10-" * d for d in TRAIN_DAYS]]
        @assert string.(historical.service_date[2:end]) == ["2026-10-" * d for d in TRAIN_DAYS]
        empty!(rows)
        for r in eachrow(historical)
            push!(rows, (label=String(r.scenario_id), delta=Int[r[col] for col in headers]))
        end
        @assert all(iszero, first(rows).delta)
        return rows, nothing
    end
    boxes = CSV.read(joinpath(TRAIN_DIR,"approach_a_candidate_boxes.csv"), DataFrame)
    b = only(eachrow(boxes[boxes.candidate_set .== name, :]))
    bounds = (b.route_22_lower_min:b.route_22_upper_min, b.route_23_lower_min:b.route_23_upper_min)
    @assert bounds == ADOPTED_BOXES[name]
    empty!(rows)
    for a in bounds[1], b23 in bounds[2]
        delta = [r=="22" ? 60*a : 60*b23 for r in data.incoming.route_id]
        push!(rows,(label="R22_$(a)_R23_$(b23)", delta=delta))
    end
    @assert length(rows)==b.scenario_count
    return rows, bounds
end

function timetable_decisions!(model, data)
    choices = [(j,k) for j in data.movable for k in data.allowed[j]]
    @variable(model, z[c in choices], Bin)
    @constraint(model, [j in data.movable], sum(z[(j,k)] for k in data.allowed[j]) == 1)
    @expression(model, x[j in data.movable], sum(k*z[(j,k)] for k in data.allowed[j]))
    function shift(id)
        j = get(data.index, id, 0)
        return j in data.movable ? x[j] : 0
    end
    for row in eachrow(data.links)
        adjusted = row.scheduled_gap_sec + 60*(shift(row.successor_trip_id)-shift(row.predecessor_trip_id))
        @constraint(model, adjusted >= row.minimum_gap_sec)
    end
    for row in eachrow(data.headways)
        adjusted = row.scheduled_headway_sec + 60*(shift(row.later_trip_id)-shift(row.earlier_trip_id))
        @constraint(model, row.minimum_headway_sec <= adjusted <= row.maximum_headway_sec)
    end
    return z,x
end

function assignment!(model, data, z, ready)
    # Scan all 37 services. A trip that is catchable under every allowed shift
    # guarantees a connection. Strict trip ordering makes every later trip dominated.
    guaranteed = findfirst(j -> data.departures[j] + 60*first(data.allowed[j]) >= ready,
                           eachindex(data.departures))
    isnothing(guaranteed) && error("No guaranteed onward service for readiness $ready")
    options = [(j,k) for j in 1:guaranteed for k in data.allowed[j] if data.departures[j]+60*k >= ready]
    earliest_trip = minimum(first, options)
    y = @variable(model, [1:length(options)], lower_bound=0)
    @constraint(model, sum(y)==1)
    cost = AffExpr(0.0)
    for (n,(j,k)) in enumerate(options)
        if j in data.movable
            if j==earliest_trip
                # This option, when selected, is the earliest catchable bus.
                @constraint(model, y[n] == z[(j,k)])
            else
                @constraint(model, y[n] <= z[(j,k)])
            end
        end
        add_to_expression!(cost, data.departures[j]+60*k-ready, y[n])
    end
    return cost
end

function build!(model, data, scenarios, bounds, full_box)
    z,x = timetable_decisions!(model,data)
    # Each score is a sum in integer waiting seconds; T is rescaled by 41*60 for mean minutes.
    @variable(model, T>=0)
    # Equal readiness implies identical catchability, costs and onward choices.
    # No capacity coupling: sharing this assignment block always permits every
    # occurrence to use its earliest catchable bus simultaneously.
    cache = Dict{Int,AffExpr}()
    function cost(ready)
        return get!(cache, ready) do
            assignment!(model, data, z, ready)
        end
    end
    if bounds === nothing || full_box
        for s in scenarios
            total = sum(cost(data.ready[i]+s.delta[i]) for i in eachindex(data.ready))
            @constraint(model, total <= T)
        end
    else
        # For a Cartesian box and additive route costs, max(a,b)[A(a)+B(b)] =
        # max(a) A(a) + max(b) B(b). Independent choices of both maxima are feasible.
        @variable(model, route_bound[1:2]>=0)
        for (p, route) in enumerate(["22","23"]), d in bounds[p]
            total = sum(cost(data.ready[i]+60*d) for i in eachindex(data.ready) if data.incoming.route_id[i]==route)
            @constraint(model, total <= route_bound[p])
        end
        @constraint(model, sum(route_bound) <= T)
    end
    @objective(model, Min, T)
    return x,length(cache)
end

function replay(data, shifts, scenarios)
    actual = copy(data.departures)
    actual[data.movable] .+= 60 .* shifts
    @assert issorted(actual)
    scores = NamedTuple[]
    for s in scenarios
        ready = data.ready .+ s.delta
        indices = searchsortedfirst.(Ref(actual), ready)
        @assert all(indices .<= length(actual))
        waits = actual[indices] .- ready
        push!(scores, (scenario_id=s.label,total_wait_sec=sum(waits),mean_wait_min=sum(waits)/(41*60),
                       max_individual_wait_sec=maximum(waits)))
    end
    return DataFrame(scores)
end

function solve_case(data, name, full_box)
    key = full_box ? name*"_full" : name
    scenarios, bounds = training_scenarios(data,name)
    model = Model(HiGHS.Optimizer)
    set_string_names_on_creation(model,false)
    set_optimizer_attribute(model,"mip_rel_gap",0.0)
    set_optimizer_attribute(model,"mip_abs_gap",0.0)
    set_optimizer_attribute(model,"threads",1)
    set_optimizer_attribute(model,"random_seed",1)
    logpath=joinpath(LOG_DIR, "jump_$(key).log")
    write(logpath, "")
    set_optimizer_attribute(model,"log_file",logpath)
    started = time_ns()
    x, unique_ready = build!(model,data,scenarios,bounds,full_box)
    built = time_ns()
    optimize!(model)
    finished = time_ns()
    status = termination_status(model)
    primal = primal_status(model)
    feasible = has_values(model) && primal==JuMP.MOI.FEASIBLE_POINT
    shifts = feasible ? [round(Int,value(x[j])) for j in data.movable] : Int[]
    scores = feasible ? replay(data,shifts,scenarios) : nothing
    replay_max = feasible ? maximum(scores.total_wait_sec) : missing
    obj = feasible ? objective_value(model) : missing
    bound = objective_bound(model)
    denom = 41*60
    summary = (experiment=key, scenarios=length(scenarios),
               formulation=(bounds!==nothing && !full_box ? "separable_box" : "scenario_epigraph"),
               shared_readiness_assignment_blocks=unique_ready, variables=num_variables(model),
               constraints=num_constraints(model;count_variable_in_set_constraints=false),
               solver=solver_name(model), julia_version=string(VERSION),
               jump_version=string(pkgversion(JuMP)), highs_jl_version=string(pkgversion(HiGHS)),
               termination_status=string(status), primal_status=string(primal),
               objective_total_sec=obj, objective_mean_min=obj/denom,
               objective_bound_total_sec=bound, objective_bound_mean_min=bound/denom,
               relative_gap=feasible ? relative_gap(model) : missing,
               absolute_gap_total_sec=feasible ? abs(obj-bound) : missing,
               build_sec=(built-started)/1e9, solver_sec=solve_time(model),
               elapsed_sec=(finished-started)/1e9, replay_worst_total_sec=replay_max,
               solver_shifts_min=join(shifts,";"))
    CSV.write(joinpath(RESULT_DIR,"jump_$(key).csv"), [summary])
    if feasible
        CSV.write(joinpath(RESULT_DIR,"jump_replay_$(key).csv"), scores)
    end
    println(summary)
    @assert feasible && status==JuMP.MOI.OPTIMAL
    @assert abs(obj - replay_max) < 1e-4 && abs(bound-replay_max) < 1e-4
    if name=="nominal"
        @assert shifts==[-2,0,-2,-1,2,0] && replay_max==30660
        @assert only(scores.max_individual_wait_sec)==1620
        @assert only(replay(data,zeros(Int,6),scenarios).total_wait_sec)==33240
    end
end

function main(args)
    isfile(joinpath(TRAIN_DIR, "freeze_manifest.json")) || error("Frozen expanded inputs are required.")
    mkpath(LOG_DIR)
    mkpath(RESULT_DIR)
    1<=length(args)<=2 || error("Pass one experiment name or all, optionally followed by full-box.")
    name=first(args)
    full_box=length(args)==2
    full_box && (args[2]!="full-box" || !(name in BOX_NAMES || name=="all-boxes")) &&
        error("full-box requires a named box or all-boxes")
    sets = if name=="all"
        EXPERIMENTS
    elseif name=="all-boxes"
        BOX_NAMES
    else
        [name]
    end
    all(in(EXPERIMENTS), sets) || error("Unknown experiment: $name")
    data=load_inputs()
    for experiment in sets
        solve_case(data, experiment, full_box)
    end
end

main(ARGS)
