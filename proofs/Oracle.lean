import Lean.Data.Json
import Brasil.Cnh
import Brasil.Cnpj
import Brasil.Cpf
import Brasil.Pis
import Brasil.Renavam
import Brasil.VoterId

/-!
`oracle eval` speaks tools/conformance/PROTOCOL.md on stdin/stdout.
`oracle describe <domain>` prints the descriptors of the Lean model as JSON,
keyed by rule id, so CI can diff them with `contract.json` (descriptor parity).
-/

open Lean Brasil Brasil.WeightedSum

namespace Oracle

/-- A character as a one-char JSON string. -/
def charJson (c : Char) : Json := Json.str (String.singleton c)

/-- An accept entry as JSON: a char, a list, or `{strict, permissive}`. -/
def acceptJson : Accept → Json
  | .char c => charJson c
  | .list cs => Json.arr (cs.map charJson).toArray
  | .modes s p => Json.mkObj [("strict", charJson s), ("permissive", Json.arr (p.map charJson).toArray)]

/-- A value-to-accept map as a JSON object keyed by the decimal value. -/
def mapJson (m : List (Nat × Accept)) : Json :=
  Json.mkObj (m.map fun (k, a) => (toString k, acceptJson a))

/-- A `mapWhen` rule as JSON, with its `if` and `map`. -/
def ruleJson (r : Rule) : Json :=
  Json.mkObj [("if", Json.mkObj [("positions", toJson r.cond.positions), ("in", toJson r.cond.values)]),
    ("map", mapJson r.map)]

/-- The contract name of a `charValue`. -/
def charValueName : CharValue → String
  | .digit => "digit"
  | .asciiMinus48 => "ascii-minus-48"

/-- The contract name of a `productTransform`. -/
def productName : Product → String
  | .plain => "none"
  | .digitSum => "digit-sum"

/-- The contract name of a `value`. -/
def valueName : ValueKind → String
  | .remainder => "remainder"
  | .complement => "complement"
  | .complementMod => "complement-mod"
  | .times10Remainder => "times10-remainder"

/-- A weighted-sum descriptor as contract JSON, field for field. -/
def descJson (d : Desc) : Json :=
  Json.mkObj ([("type", Json.str "weighted-sum"), ("target", toJson d.target), ("inputs", toJson d.inputs),
    ("charValue", Json.str (charValueName d.charValue)), ("weights", toJson d.weights),
    ("productTransform", Json.str (productName d.product)), ("modulus", toJson d.modulus),
    ("value", Json.str (valueName d.valueKind)), ("map", mapJson d.map)] ++
    (if d.mapWhen.isEmpty then [] else [("mapWhen", Json.arr (d.mapWhen.map ruleJson).toArray)]))

/-- Custom descriptors (contract-format 4.3) name their Lean definition; the steps are prose. -/
def customJson (lean : String) : Json :=
  Json.mkObj [("type", Json.str "custom"), ("lean", Json.str lean)]

/-- The modelled descriptors of each domain, by rule id. -/
def descriptors : String → Option (List (String × Json))
  | "cpf" => some [("cpf.R3", descJson Cpf.r3), ("cpf.R4", descJson Cpf.r4)]
  | "cnh" => some [("cnh.R4", customJson "Brasil.Cnh.checkDigits"),
      ("cnh.R5", customJson "Brasil.Cnh.checkDigits")]
  | "pis" => some [("pis.R4", descJson Pis.dv)]
  | "renavam" => some [("renavam.R6", descJson Renavam.dv)]
  | "cnpj" => some [("cnpj.R5", descJson Cnpj.r5), ("cnpj.R6", descJson Cnpj.r6)]
  | "voterId" => some [("voterId.R5", descJson VoterId.r5), ("voterId.R6", descJson VoterId.r6)]
  | _ => none

/-- Option names set in the request (C-SIG options). -/
def keysOf : Json → List String
  | .obj kvs => kvs.keys
  | _ => []

/-- Unknown option names are invalid_argument (interp.check_options). -/
def checkKeys (opts : Json) (allowed : List String) : Except Kind Unit := do
  for k in keysOf opts do
    unless allowed.contains k do throw .invalidArgument

/-- A boolean option; absent or null (C-OPT-2) means its default `false`, a non-boolean is invalid_argument. -/
def boolOpt (opts : Json) (allowed : List String) (name : String) : Except Kind Bool := do
  checkKeys opts allowed
  match opts.getObjVal? name with
  | .ok (.bool b) => pure b
  | .ok .null | .error _ => pure false
  | .ok _ => throw .invalidArgument

/-- C-NORM-1: identifiers are strings only; anything else is invalid_input. -/
def strArg (args : Array Json) : Option String :=
  match (args[0]? : Option Json) with
  | some (.str s) => some s
  | _ => none

/-- The first argument as a string, or invalid_input (C-NORM-1). -/
def strOr (args : Array Json) : Except Kind String :=
  match strArg args with
  | some s => pure s
  | none => throw .invalidInput

/-- The `mode` option (C-MODE-1): `permissive` when absent or null (C-OPT-2); any other value is invalid_argument. -/
def modeOpt (opts : Json) : Except Kind Mode := do
  checkKeys opts ["mode"]
  match opts.getObjVal? "mode" with
  | .ok (.str "strict") => pure .strict
  | .ok (.str "permissive") | .ok .null | .error _ => pure .permissive
  | .ok _ => throw .invalidArgument

/-- One call. `none`: the function is not modelled here. -/
def call (fn : String) (args : Array Json) (opts : Json) : Option (Except Kind Json) :=
  match fn with
  | "cpf.isValid" => some do
      checkKeys opts []
      pure (Json.bool (match strArg args with
        | some s => Cpf.isValid s
        | none => false))
  | "cpf.format" => some do
      let ob ← boolOpt opts ["obfuscate"] "obfuscate"
      toJson <$> (Cpf.format (← strOr args) ob)
  | "cpf.parse" => some do
      checkKeys opts []
      toJson <$> (Cpf.parse (← strOr args))
  | "cpf.generate" => some do
      let f ← boolOpt opts ["formatted"] "formatted"
      pure (toJson (Cpf.generate f))
  | "cpf.getInfo" => some do
      checkKeys opts []
      let i ← Cpf.getInfo (← strOr args)
      pure (Json.mkObj [("fiscalRegion", toJson i.fiscalRegion), ("states", toJson i.states)])
  | "cnh.isValid" => some do
      checkKeys opts []
      pure (Json.bool (match strArg args with
        | some s => Cnh.isValid s
        | none => false))
  | "cnh.parse" => some do
      checkKeys opts []
      toJson <$> (Cnh.parse (← strOr args))
  | "cnh.generate" => some do
      checkKeys opts []
      pure (toJson Cnh.generate)
  | "pis.isValid" => some do
      checkKeys opts []
      pure (Json.bool (match strArg args with
        | some s => Pis.isValid s
        | none => false))
  | "pis.format" => some do
      checkKeys opts []
      toJson <$> (Pis.format (← strOr args))
  | "pis.parse" => some do
      checkKeys opts []
      toJson <$> (Pis.parse (← strOr args))
  | "pis.generate" => some do
      let f ← boolOpt opts ["formatted"] "formatted"
      pure (toJson (Pis.generate f))
  | "renavam.isValid" => some do
      checkKeys opts []
      pure (Json.bool (match strArg args with
        | some s => Renavam.isValid s
        | none => false))
  | "renavam.generate" => some do
      checkKeys opts []
      pure (toJson Renavam.generate)
  | "cnpj.isValid" => some do
      checkKeys opts []
      pure (Json.bool (match strArg args with
        | some s => Cnpj.isValid s
        | none => false))
  | "cnpj.format" => some do
      checkKeys opts []
      toJson <$> (Cnpj.format (← strOr args))
  | "cnpj.parse" => some do
      checkKeys opts []
      toJson <$> (Cnpj.parse (← strOr args))
  | "cnpj.getInfo" => some do
      checkKeys opts []
      let i ← Cnpj.getInfo (← strOr args)
      pure (Json.mkObj [("root", toJson i.root), ("branch", toJson i.branch),
        ("checkDigits", toJson i.checkDigits)])
  | "cnpj.generate" => some do
      let f ← boolOpt opts ["formatted"] "formatted"
      pure (toJson (Cnpj.generate f))
  | "voterId.isValid" => some do
      let m ← modeOpt opts
      pure (Json.bool (match strArg args with
        | some s => VoterId.isValid s m
        | none => false))
  | "voterId.parse" => some do
      checkKeys opts []
      toJson <$> (VoterId.parse (← strOr args))
  | "voterId.generate" => some do
      checkKeys opts []
      pure (toJson VoterId.generate)
  | "voterId.getInfo" => some do
      checkKeys opts []
      let uf ← VoterId.getInfo (← strOr args)
      pure (Json.mkObj [("uf", toJson uf)])
  | _ => none

/-- The JSON reply for one call: `unknown`, `returns`, or `error`. -/
def respond (fn : String) : Option (Except Kind Json) → Json
  | none => Json.mkObj [("unknown", Json.str fn)]
  | some (.ok j) => Json.mkObj [("returns", j)]
  | some (.error k) =>
    Json.mkObj [("error", Json.mkObj [("kind", Json.str k.name), ("function", Json.str fn)])]

/-- Answer one request line (PROTOCOL.md) with its JSON reply. -/
def handleLine (line : String) : Json :=
  match Json.parse line with
  | .error e => Json.mkObj [("crash", Json.str s!"bad request: {e}")]
  | .ok req =>
    let fn := (req.getObjValAs? String "fn").toOption.getD ""
    let args := match req.getObjVal? "args" with
      | .ok (.arr a) => a
      | _ => #[]
    let opts := (req.getObjVal? "options").toOption.getD (Json.mkObj [])
    respond fn (call fn args opts)

/-- Answer request lines until end of input, one reply per line. -/
partial def serve (stdin stdout : IO.FS.Stream) : IO Unit := do
  let line ← stdin.getLine
  if line.isEmpty then return
  let t := line.trimAscii.toString
  unless t.isEmpty do
    stdout.putStrLn (handleLine t).compress
    stdout.flush
  serve stdin stdout

end Oracle

/-- `oracle eval` serves requests; `oracle describe <domain>` prints descriptors. -/
def main (args : List String) : IO UInt32 := do
  match args with
  | ["eval"] =>
    Oracle.serve (← IO.getStdin) (← IO.getStdout)
    return 0
  | ["describe", domain] =>
    match Oracle.descriptors domain with
    | some ds =>
      IO.println (Json.mkObj ds).pretty
      return 0
    | none =>
      IO.eprintln s!"oracle describe: no model for {domain}"
      return 2
  | _ =>
    IO.eprintln "usage: oracle eval | oracle describe <domain>"
    return 2
