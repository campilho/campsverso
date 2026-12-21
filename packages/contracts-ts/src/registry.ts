/* GERADO por tools/contracts-ts a partir de contracts/: não editar à mão. */
import type * as T from "./types.ts";

export type Visibility = "world" | "agent" | "observer" | "internal";
export type Kind = "event" | "command";

export interface ContractTypeInfo {
  readonly kind: Kind;
  readonly visibility: Visibility;
  readonly producer: string;
  readonly dataschema: string;
}

export const CONTRACT_TYPES = {
  "campsverso.action.accepted.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/action/accepted.v1",
  },
  "campsverso.action.completed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/action/completed.v1",
  },
  "campsverso.action.effects_explained.v1": {
    kind: "event",
    visibility: "internal",
    producer: "kernel",
    dataschema: "contracts://events/action/effects_explained.v1",
  },
  "campsverso.action.failed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/action/failed.v1",
  },
  "campsverso.action.rejected.v1": {
    kind: "event",
    visibility: "agent",
    producer: "kernel",
    dataschema: "contracts://events/action/rejected.v1",
  },
  "campsverso.avatar.decision_requested.v1": {
    kind: "event",
    visibility: "agent",
    producer: "kernel",
    dataschema: "contracts://events/avatar/decision_requested.v1",
  },
  "campsverso.avatar.entered.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/avatar/entered.v1",
  },
  "campsverso.avatar.fainted.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/avatar/fainted.v1",
  },
  "campsverso.avatar.left.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/avatar/left.v1",
  },
  "campsverso.avatar.possessed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/avatar/possessed.v1",
  },
  "campsverso.avatar.released.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/avatar/released.v1",
  },
  "campsverso.avatar.sleep.ended.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/avatar/sleep.ended.v1",
  },
  "campsverso.avatar.sleep.ended.v2": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/avatar/sleep.ended.v2",
  },
  "campsverso.avatar.sleep.started.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/avatar/sleep.started.v1",
  },
  "campsverso.avatar.sleep.started.v2": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/avatar/sleep.started.v2",
  },
  "campsverso.avatar.spoke.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/avatar/spoke.v1",
  },
  "campsverso.cmd.action.propose.v1": {
    kind: "command",
    visibility: "observer",
    producer: "controller",
    dataschema: "contracts://commands/action/propose.v1",
  },
  "campsverso.cmd.avatar.possess.v1": {
    kind: "command",
    visibility: "observer",
    producer: "operator",
    dataschema: "contracts://commands/avatar/possess.v1",
  },
  "campsverso.cmd.avatar.release.v1": {
    kind: "command",
    visibility: "observer",
    producer: "operator",
    dataschema: "contracts://commands/avatar/release.v1",
  },
  "campsverso.cmd.clock.catch_up.v1": {
    kind: "command",
    visibility: "observer",
    producer: "kernel",
    dataschema: "contracts://commands/clock/catch_up.v1",
  },
  "campsverso.cmd.clock.pause.v1": {
    kind: "command",
    visibility: "observer",
    producer: "operator",
    dataschema: "contracts://commands/clock/pause.v1",
  },
  "campsverso.cmd.clock.resume.v1": {
    kind: "command",
    visibility: "observer",
    producer: "operator",
    dataschema: "contracts://commands/clock/resume.v1",
  },
  "campsverso.cmd.clock.set_mode.v1": {
    kind: "command",
    visibility: "observer",
    producer: "operator",
    dataschema: "contracts://commands/clock/set_mode.v1",
  },
  "campsverso.cmd.clock.set_scale.v1": {
    kind: "command",
    visibility: "observer",
    producer: "operator",
    dataschema: "contracts://commands/clock/set_scale.v1",
  },
  "campsverso.cmd.clock.step.v1": {
    kind: "command",
    visibility: "observer",
    producer: "operator",
    dataschema: "contracts://commands/clock/step.v1",
  },
  "campsverso.cmd.office.delivery.send_back.v1": {
    kind: "command",
    visibility: "observer",
    producer: "codehost",
    dataschema: "contracts://commands/office/delivery.send_back.v1",
  },
  "campsverso.cmd.office.hand.answer.v1": {
    kind: "command",
    visibility: "observer",
    producer: "phone",
    dataschema: "contracts://commands/office/hand.answer.v1",
  },
  "campsverso.cmd.office.homologation.fail.v1": {
    kind: "command",
    visibility: "observer",
    producer: "operator",
    dataschema: "contracts://commands/office/homologation.fail.v1",
  },
  "campsverso.cmd.office.phone.note.v1": {
    kind: "command",
    visibility: "observer",
    producer: "phone",
    dataschema: "contracts://commands/office/phone.note.v1",
  },
  "campsverso.cmd.office.project.design.v1": {
    kind: "command",
    visibility: "observer",
    producer: "codehost",
    dataschema: "contracts://commands/office/project.design.v1",
  },
  "campsverso.cmd.office.project.homologate.v1": {
    kind: "command",
    visibility: "observer",
    producer: "operator",
    dataschema: "contracts://commands/office/project.homologate.v1",
  },
  "campsverso.cmd.office.project.plan.v1": {
    kind: "command",
    visibility: "observer",
    producer: "codehost",
    dataschema: "contracts://commands/office/project.plan.v1",
  },
  "campsverso.cmd.office.project.report.v1": {
    kind: "command",
    visibility: "observer",
    producer: "codehost",
    dataschema: "contracts://commands/office/project.report.v1",
  },
  "campsverso.cmd.office.pull_request.report.v1": {
    kind: "command",
    visibility: "observer",
    producer: "codehost",
    dataschema: "contracts://commands/office/pull_request.report.v1",
  },
  "campsverso.cmd.office.pull_request.review.v1": {
    kind: "command",
    visibility: "observer",
    producer: "codehost",
    dataschema: "contracts://commands/office/pull_request.review.v1",
  },
  "campsverso.cmd.office.question.answer.v1": {
    kind: "command",
    visibility: "observer",
    producer: "phone",
    dataschema: "contracts://commands/office/question.answer.v1",
  },
  "campsverso.cmd.office.session.pause.v1": {
    kind: "command",
    visibility: "observer",
    producer: "phone",
    dataschema: "contracts://commands/office/session.pause.v1",
  },
  "campsverso.cmd.office.visit.close.v1": {
    kind: "command",
    visibility: "observer",
    producer: "phone",
    dataschema: "contracts://commands/office/visit.close.v1",
  },
  "campsverso.cmd.office.visit.open.v1": {
    kind: "command",
    visibility: "observer",
    producer: "phone",
    dataschema: "contracts://commands/office/visit.open.v1",
  },
  "campsverso.cmd.ops.budget.set.v1": {
    kind: "command",
    visibility: "observer",
    producer: "operator",
    dataschema: "contracts://commands/ops/budget.set.v1",
  },
  "campsverso.cmd.ops.minds.switch.v1": {
    kind: "command",
    visibility: "observer",
    producer: "phone",
    dataschema: "contracts://commands/ops/minds.switch.v1",
  },
  "campsverso.cmd.ops.phone.pair.v1": {
    kind: "command",
    visibility: "observer",
    producer: "operator",
    dataschema: "contracts://commands/ops/phone.pair.v1",
  },
  "campsverso.cmd.rules.toggle.v1": {
    kind: "command",
    visibility: "observer",
    producer: "operator",
    dataschema: "contracts://commands/rules/toggle.v1",
  },
  "campsverso.cmd.world.version.record.v1": {
    kind: "command",
    visibility: "observer",
    producer: "kernel",
    dataschema: "contracts://commands/world/version.record.v1",
  },
  "campsverso.cognition.instructions.published.v1": {
    kind: "event",
    visibility: "observer",
    producer: "controller",
    dataschema: "contracts://events/cognition/instructions.published.v1",
  },
  "campsverso.economy.labor.dismissed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/economy/labor.dismissed.v1",
  },
  "campsverso.economy.labor.ended.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/economy/labor.ended.v1",
  },
  "campsverso.economy.labor.hired.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/economy/labor.hired.v1",
  },
  "campsverso.economy.order.accepted.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/economy/order.accepted.v1",
  },
  "campsverso.economy.order.delivered.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/economy/order.delivered.v1",
  },
  "campsverso.economy.order.expired.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/economy/order.expired.v1",
  },
  "campsverso.economy.order.posted.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/economy/order.posted.v1",
  },
  "campsverso.farm.buyer.paid.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/farm/buyer.paid.v1",
  },
  "campsverso.farm.crop.eaten.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/farm/crop.eaten.v1",
  },
  "campsverso.farm.crop.knocked_down.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/farm/crop.knocked_down.v1",
  },
  "campsverso.farm.crop.matured.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/farm/crop.matured.v1",
  },
  "campsverso.farm.crop.withered.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/farm/crop.withered.v1",
  },
  "campsverso.knowledge.asked.v1": {
    kind: "event",
    visibility: "observer",
    producer: "knowledge",
    dataschema: "contracts://events/knowledge/asked.v1",
  },
  "campsverso.llm.call.completed.v1": {
    kind: "event",
    visibility: "observer",
    producer: "controller|codehost",
    dataschema: "contracts://events/llm/call.completed.v1",
  },
  "campsverso.llm.call.failed.v1": {
    kind: "event",
    visibility: "observer",
    producer: "controller|codehost",
    dataschema: "contracts://events/llm/call.failed.v1",
  },
  "campsverso.memory.belief.formed.v1": {
    kind: "event",
    visibility: "observer",
    producer: "controller",
    dataschema: "contracts://events/memory/belief.formed.v1",
  },
  "campsverso.memory.belief.retracted.v1": {
    kind: "event",
    visibility: "observer",
    producer: "controller",
    dataschema: "contracts://events/memory/belief.retracted.v1",
  },
  "campsverso.memory.belief.updated.v1": {
    kind: "event",
    visibility: "observer",
    producer: "controller",
    dataschema: "contracts://events/memory/belief.updated.v1",
  },
  "campsverso.memory.noted.v1": {
    kind: "event",
    visibility: "observer",
    producer: "controller",
    dataschema: "contracts://events/memory/noted.v1",
  },
  "campsverso.memory.reflected.v1": {
    kind: "event",
    visibility: "observer",
    producer: "controller",
    dataschema: "contracts://events/memory/reflected.v1",
  },
  "campsverso.office.hand.answered.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/hand.answered.v1",
  },
  "campsverso.office.hand.expired.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/hand.expired.v1",
  },
  "campsverso.office.hand.phoned.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/hand.phoned.v1",
  },
  "campsverso.office.hand.raised.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/hand.raised.v1",
  },
  "campsverso.office.light.switched.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/light.switched.v1",
  },
  "campsverso.office.limit.reached.v1": {
    kind: "event",
    visibility: "observer",
    producer: "kernel|phone|controller",
    dataschema: "contracts://events/office/limit.reached.v1",
  },
  "campsverso.office.meeting.called.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/meeting.called.v1",
  },
  "campsverso.office.meeting.closed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/meeting.closed.v1",
  },
  "campsverso.office.meeting.passed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/meeting.passed.v1",
  },
  "campsverso.office.meeting.said.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/meeting.said.v1",
  },
  "campsverso.office.meeting.started.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/meeting.started.v1",
  },
  "campsverso.office.phone.noted.v1": {
    kind: "event",
    visibility: "observer",
    producer: "kernel",
    dataschema: "contracts://events/office/phone.noted.v1",
  },
  "campsverso.office.phone.received.v1": {
    kind: "event",
    visibility: "observer",
    producer: "phone",
    dataschema: "contracts://events/office/phone.received.v1",
  },
  "campsverso.office.phone.sent.v1": {
    kind: "event",
    visibility: "observer",
    producer: "phone",
    dataschema: "contracts://events/office/phone.sent.v1",
  },
  "campsverso.office.project.adjusted.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/project.adjusted.v1",
  },
  "campsverso.office.project.archived.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/project.archived.v1",
  },
  "campsverso.office.project.designed.v1": {
    kind: "event",
    visibility: "observer",
    producer: "kernel",
    dataschema: "contracts://events/office/project.designed.v1",
  },
  "campsverso.office.project.homologated.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/project.homologated.v1",
  },
  "campsverso.office.project.homologation_failed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/project.homologation_failed.v1",
  },
  "campsverso.office.project.integrated.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/project.integrated.v1",
  },
  "campsverso.office.project.opened.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/project.opened.v1",
  },
  "campsverso.office.project.plan_proposed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/project.plan_proposed.v1",
  },
  "campsverso.office.project.planned.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/project.planned.v1",
  },
  "campsverso.office.project.pr_closed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/project.pr_closed.v1",
  },
  "campsverso.office.project.pr_opened.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/project.pr_opened.v1",
  },
  "campsverso.office.project.promoted.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/project.promoted.v1",
  },
  "campsverso.office.project.requested.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/project.requested.v1",
  },
  "campsverso.office.project.specified.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/project.specified.v1",
  },
  "campsverso.office.question.answered.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/question.answered.v1",
  },
  "campsverso.office.question.raised.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/question.raised.v1",
  },
  "campsverso.office.reflection.chosen.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/reflection.chosen.v1",
  },
  "campsverso.office.session.closed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/session.closed.v1",
  },
  "campsverso.office.session.opened.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/session.opened.v1",
  },
  "campsverso.office.session.pause_requested.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/session.pause_requested.v1",
  },
  "campsverso.office.staff.dismissed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/staff.dismissed.v1",
  },
  "campsverso.office.staff.summoned.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/staff.summoned.v1",
  },
  "campsverso.office.ticket.accepted.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.accepted.v1",
  },
  "campsverso.office.ticket.approved.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.approved.v1",
  },
  "campsverso.office.ticket.archived.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.archived.v1",
  },
  "campsverso.office.ticket.created.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.created.v1",
  },
  "campsverso.office.ticket.delivered.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.delivered.v1",
  },
  "campsverso.office.ticket.escalated.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.escalated.v1",
  },
  "campsverso.office.ticket.parked.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.parked.v1",
  },
  "campsverso.office.ticket.pr_closed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.pr_closed.v1",
  },
  "campsverso.office.ticket.pr_merged.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.pr_merged.v1",
  },
  "campsverso.office.ticket.pr_opened.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.pr_opened.v1",
  },
  "campsverso.office.ticket.pr_reviewed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.pr_reviewed.v1",
  },
  "campsverso.office.ticket.pr_updated.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.pr_updated.v1",
  },
  "campsverso.office.ticket.released.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.released.v1",
  },
  "campsverso.office.ticket.returned.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.returned.v1",
  },
  "campsverso.office.ticket.returned.v2": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.returned.v2",
  },
  "campsverso.office.ticket.split.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.split.v1",
  },
  "campsverso.office.ticket.stuck.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.stuck.v1",
  },
  "campsverso.office.ticket.taken.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/ticket.taken.v1",
  },
  "campsverso.office.visit.closed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/visit.closed.v1",
  },
  "campsverso.office.visit.opened.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/office/visit.opened.v1",
  },
  "campsverso.ops.budget.exceeded.v1": {
    kind: "event",
    visibility: "observer",
    producer: "budget",
    dataschema: "contracts://events/ops/budget.exceeded.v1",
  },
  "campsverso.ops.budget.exceeded.v2": {
    kind: "event",
    visibility: "observer",
    producer: "budget",
    dataschema: "contracts://events/ops/budget.exceeded.v2",
  },
  "campsverso.ops.budget.exceeded.v3": {
    kind: "event",
    visibility: "observer",
    producer: "budget",
    dataschema: "contracts://events/ops/budget.exceeded.v3",
  },
  "campsverso.ops.budget.limits_changed.v1": {
    kind: "event",
    visibility: "observer",
    producer: "budget",
    dataschema: "contracts://events/ops/budget.limits_changed.v1",
  },
  "campsverso.ops.budget.threshold_reached.v1": {
    kind: "event",
    visibility: "observer",
    producer: "budget",
    dataschema: "contracts://events/ops/budget.threshold_reached.v1",
  },
  "campsverso.ops.budget.threshold_reached.v2": {
    kind: "event",
    visibility: "observer",
    producer: "budget",
    dataschema: "contracts://events/ops/budget.threshold_reached.v2",
  },
  "campsverso.ops.budget.threshold_reached.v3": {
    kind: "event",
    visibility: "observer",
    producer: "budget",
    dataschema: "contracts://events/ops/budget.threshold_reached.v3",
  },
  "campsverso.ops.minds.switched.v1": {
    kind: "event",
    visibility: "observer",
    producer: "budget",
    dataschema: "contracts://events/ops/minds.switched.v1",
  },
  "campsverso.perception.delivered.v1": {
    kind: "event",
    visibility: "agent",
    producer: "perception",
    dataschema: "contracts://events/perception/delivered.v1",
  },
  "campsverso.perception.updated.v1": {
    kind: "event",
    visibility: "agent",
    producer: "perception",
    dataschema: "contracts://events/perception/updated.v1",
  },
  "campsverso.rules.effect_applied.v1": {
    kind: "event",
    visibility: "internal",
    producer: "kernel",
    dataschema: "contracts://events/rules/effect_applied.v1",
  },
  "campsverso.rules.loaded.v1": {
    kind: "event",
    visibility: "internal",
    producer: "kernel",
    dataschema: "contracts://events/rules/loaded.v1",
  },
  "campsverso.rules.toggled.v1": {
    kind: "event",
    visibility: "internal",
    producer: "kernel",
    dataschema: "contracts://events/rules/toggled.v1",
  },
  "campsverso.workshop.computer.changed.v1": {
    kind: "event",
    visibility: "observer",
    producer: "controller",
    dataschema: "contracts://events/workshop/computer.changed.v1",
  },
  "campsverso.workshop.robot_called.v1": {
    kind: "event",
    visibility: "observer",
    producer: "controller",
    dataschema: "contracts://events/workshop/robot_called.v1",
  },
  "campsverso.workshop.robot_started.v1": {
    kind: "event",
    visibility: "observer",
    producer: "controller",
    dataschema: "contracts://events/workshop/robot_started.v1",
  },
  "campsverso.workshop.session_finished.v1": {
    kind: "event",
    visibility: "observer",
    producer: "controller",
    dataschema: "contracts://events/workshop/session_finished.v1",
  },
  "campsverso.workshop.step.v1": {
    kind: "event",
    visibility: "observer",
    producer: "controller",
    dataschema: "contracts://events/workshop/step.v1",
  },
  "campsverso.workshop.step.v2": {
    kind: "event",
    visibility: "observer",
    producer: "controller",
    dataschema: "contracts://events/workshop/step.v2",
  },
  "campsverso.world.clock.caught_up.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/clock.caught_up.v1",
  },
  "campsverso.world.clock.jumped.v1": {
    kind: "event",
    visibility: "internal",
    producer: "kernel",
    dataschema: "contracts://events/world/clock.jumped.v1",
  },
  "campsverso.world.clock.mode_changed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/clock.mode_changed.v1",
  },
  "campsverso.world.clock.paused.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/clock.paused.v1",
  },
  "campsverso.world.clock.phase_changed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/clock.phase_changed.v1",
  },
  "campsverso.world.clock.resumed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/clock.resumed.v1",
  },
  "campsverso.world.clock.scale_changed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/clock.scale_changed.v1",
  },
  "campsverso.world.clock.season_changed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/clock.season_changed.v1",
  },
  "campsverso.world.clock.stepped.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/clock.stepped.v1",
  },
  "campsverso.world.command.rejected.v1": {
    kind: "event",
    visibility: "observer",
    producer: "kernel",
    dataschema: "contracts://events/world/command.rejected.v1",
  },
  "campsverso.world.entity.despawned.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/entity.despawned.v1",
  },
  "campsverso.world.entity.move_interrupted.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/entity.move_interrupted.v1",
  },
  "campsverso.world.entity.moved.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/entity.moved.v1",
  },
  "campsverso.world.entity.spawned.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/entity.spawned.v1",
  },
  "campsverso.world.entity.state_changed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/entity.state_changed.v1",
  },
  "campsverso.world.entity.stored.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/entity.stored.v1",
  },
  "campsverso.world.item.consumed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/item.consumed.v1",
  },
  "campsverso.world.item.created.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/item.created.v1",
  },
  "campsverso.world.item.transferred.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/item.transferred.v1",
  },
  "campsverso.world.need.changed.v1": {
    kind: "event",
    visibility: "agent",
    producer: "kernel",
    dataschema: "contracts://events/world/need.changed.v1",
  },
  "campsverso.world.need.threshold_crossed.v1": {
    kind: "event",
    visibility: "agent",
    producer: "kernel",
    dataschema: "contracts://events/world/need.threshold_crossed.v1",
  },
  "campsverso.world.session.started.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/session.started.v1",
  },
  "campsverso.world.session.started.v2": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/session.started.v2",
  },
  "campsverso.world.snapshot.created.v1": {
    kind: "event",
    visibility: "internal",
    producer: "kernel",
    dataschema: "contracts://events/world/snapshot.created.v1",
  },
  "campsverso.world.version.changed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/version.changed.v1",
  },
  "campsverso.world.weather.changed.v1": {
    kind: "event",
    visibility: "world",
    producer: "kernel",
    dataschema: "contracts://events/world/weather.changed.v1",
  },
} as const satisfies Record<string, ContractTypeInfo>;

export type ContractTypeName = keyof typeof CONTRACT_TYPES;

export interface PayloadByType {
  "campsverso.action.accepted.v1": T.ActionAcceptedV1;
  "campsverso.action.completed.v1": T.ActionCompletedV1;
  "campsverso.action.effects_explained.v1": T.ActionEffectsExplainedV1;
  "campsverso.action.failed.v1": T.ActionFailedV1;
  "campsverso.action.rejected.v1": T.ActionRejectedV1;
  "campsverso.avatar.decision_requested.v1": T.AvatarDecisionRequestedV1;
  "campsverso.avatar.entered.v1": T.AvatarEnteredV1;
  "campsverso.avatar.fainted.v1": T.AvatarFaintedV1;
  "campsverso.avatar.left.v1": T.AvatarLeftV1;
  "campsverso.avatar.possessed.v1": T.AvatarPossessedV1;
  "campsverso.avatar.released.v1": T.AvatarReleasedV1;
  "campsverso.avatar.sleep.ended.v1": T.AvatarSleepEndedV1;
  "campsverso.avatar.sleep.ended.v2": T.AvatarSleepEndedV2;
  "campsverso.avatar.sleep.started.v1": T.AvatarSleepStartedV1;
  "campsverso.avatar.sleep.started.v2": T.AvatarSleepStartedV2;
  "campsverso.avatar.spoke.v1": T.AvatarSpokeV1;
  "campsverso.cmd.action.propose.v1": T.CmdActionProposeV1;
  "campsverso.cmd.avatar.possess.v1": T.CmdAvatarPossessV1;
  "campsverso.cmd.avatar.release.v1": T.CmdAvatarReleaseV1;
  "campsverso.cmd.clock.catch_up.v1": T.CmdClockCatchUpV1;
  "campsverso.cmd.clock.pause.v1": T.CmdClockPauseV1;
  "campsverso.cmd.clock.resume.v1": T.CmdClockResumeV1;
  "campsverso.cmd.clock.set_mode.v1": T.CmdClockSetModeV1;
  "campsverso.cmd.clock.set_scale.v1": T.CmdClockSetScaleV1;
  "campsverso.cmd.clock.step.v1": T.CmdClockStepV1;
  "campsverso.cmd.office.delivery.send_back.v1": T.CmdOfficeDeliverySendBackV1;
  "campsverso.cmd.office.hand.answer.v1": T.CmdOfficeHandAnswerV1;
  "campsverso.cmd.office.homologation.fail.v1": T.CmdOfficeHomologationFailV1;
  "campsverso.cmd.office.phone.note.v1": T.CmdOfficePhoneNoteV1;
  "campsverso.cmd.office.project.design.v1": T.CmdOfficeProjectDesignV1;
  "campsverso.cmd.office.project.homologate.v1": T.CmdOfficeProjectHomologateV1;
  "campsverso.cmd.office.project.plan.v1": T.CmdOfficeProjectPlanV1;
  "campsverso.cmd.office.project.report.v1": T.CmdOfficeProjectReportV1;
  "campsverso.cmd.office.pull_request.report.v1": T.CmdOfficePullRequestReportV1;
  "campsverso.cmd.office.pull_request.review.v1": T.CmdOfficePullRequestReviewV1;
  "campsverso.cmd.office.question.answer.v1": T.CmdOfficeQuestionAnswerV1;
  "campsverso.cmd.office.session.pause.v1": T.CmdOfficeSessionPauseV1;
  "campsverso.cmd.office.visit.close.v1": T.CmdOfficeVisitCloseV1;
  "campsverso.cmd.office.visit.open.v1": T.CmdOfficeVisitOpenV1;
  "campsverso.cmd.ops.budget.set.v1": T.CmdOpsBudgetSetV1;
  "campsverso.cmd.ops.minds.switch.v1": T.CmdOpsMindsSwitchV1;
  "campsverso.cmd.ops.phone.pair.v1": T.CmdOpsPhonePairV1;
  "campsverso.cmd.rules.toggle.v1": T.CmdRulesToggleV1;
  "campsverso.cmd.world.version.record.v1": T.CmdWorldVersionRecordV1;
  "campsverso.cognition.instructions.published.v1": T.CognitionInstructionsPublishedV1;
  "campsverso.economy.labor.dismissed.v1": T.EconomyLaborDismissedV1;
  "campsverso.economy.labor.ended.v1": T.EconomyLaborEndedV1;
  "campsverso.economy.labor.hired.v1": T.EconomyLaborHiredV1;
  "campsverso.economy.order.accepted.v1": T.EconomyOrderAcceptedV1;
  "campsverso.economy.order.delivered.v1": T.EconomyOrderDeliveredV1;
  "campsverso.economy.order.expired.v1": T.EconomyOrderExpiredV1;
  "campsverso.economy.order.posted.v1": T.EconomyOrderPostedV1;
  "campsverso.farm.buyer.paid.v1": T.FarmBuyerPaidV1;
  "campsverso.farm.crop.eaten.v1": T.FarmCropEatenV1;
  "campsverso.farm.crop.knocked_down.v1": T.FarmCropKnockedDownV1;
  "campsverso.farm.crop.matured.v1": T.FarmCropMaturedV1;
  "campsverso.farm.crop.withered.v1": T.FarmCropWitheredV1;
  "campsverso.knowledge.asked.v1": T.KnowledgeAskedV1;
  "campsverso.llm.call.completed.v1": T.LlmCallCompletedV1;
  "campsverso.llm.call.failed.v1": T.LlmCallFailedV1;
  "campsverso.memory.belief.formed.v1": T.MemoryBeliefFormedV1;
  "campsverso.memory.belief.retracted.v1": T.MemoryBeliefRetractedV1;
  "campsverso.memory.belief.updated.v1": T.MemoryBeliefUpdatedV1;
  "campsverso.memory.noted.v1": T.MemoryNotedV1;
  "campsverso.memory.reflected.v1": T.MemoryReflectedV1;
  "campsverso.office.hand.answered.v1": T.OfficeHandAnsweredV1;
  "campsverso.office.hand.expired.v1": T.OfficeHandExpiredV1;
  "campsverso.office.hand.phoned.v1": T.OfficeHandPhonedV1;
  "campsverso.office.hand.raised.v1": T.OfficeHandRaisedV1;
  "campsverso.office.light.switched.v1": T.OfficeLightSwitchedV1;
  "campsverso.office.limit.reached.v1": T.OfficeLimitReachedV1;
  "campsverso.office.meeting.called.v1": T.OfficeMeetingCalledV1;
  "campsverso.office.meeting.closed.v1": T.OfficeMeetingClosedV1;
  "campsverso.office.meeting.passed.v1": T.OfficeMeetingPassedV1;
  "campsverso.office.meeting.said.v1": T.OfficeMeetingSaidV1;
  "campsverso.office.meeting.started.v1": T.OfficeMeetingStartedV1;
  "campsverso.office.phone.noted.v1": T.OfficePhoneNotedV1;
  "campsverso.office.phone.received.v1": T.OfficePhoneReceivedV1;
  "campsverso.office.phone.sent.v1": T.OfficePhoneSentV1;
  "campsverso.office.project.adjusted.v1": T.OfficeProjectAdjustedV1;
  "campsverso.office.project.archived.v1": T.OfficeProjectArchivedV1;
  "campsverso.office.project.designed.v1": T.OfficeProjectDesignedV1;
  "campsverso.office.project.homologated.v1": T.OfficeProjectHomologatedV1;
  "campsverso.office.project.homologation_failed.v1": T.OfficeProjectHomologationFailedV1;
  "campsverso.office.project.integrated.v1": T.OfficeProjectIntegratedV1;
  "campsverso.office.project.opened.v1": T.OfficeProjectOpenedV1;
  "campsverso.office.project.plan_proposed.v1": T.OfficeProjectPlanProposedV1;
  "campsverso.office.project.planned.v1": T.OfficeProjectPlannedV1;
  "campsverso.office.project.pr_closed.v1": T.OfficeProjectPrClosedV1;
  "campsverso.office.project.pr_opened.v1": T.OfficeProjectPrOpenedV1;
  "campsverso.office.project.promoted.v1": T.OfficeProjectPromotedV1;
  "campsverso.office.project.requested.v1": T.OfficeProjectRequestedV1;
  "campsverso.office.project.specified.v1": T.OfficeProjectSpecifiedV1;
  "campsverso.office.question.answered.v1": T.OfficeQuestionAnsweredV1;
  "campsverso.office.question.raised.v1": T.OfficeQuestionRaisedV1;
  "campsverso.office.reflection.chosen.v1": T.OfficeReflectionChosenV1;
  "campsverso.office.session.closed.v1": T.OfficeSessionClosedV1;
  "campsverso.office.session.opened.v1": T.OfficeSessionOpenedV1;
  "campsverso.office.session.pause_requested.v1": T.OfficeSessionPauseRequestedV1;
  "campsverso.office.staff.dismissed.v1": T.OfficeStaffDismissedV1;
  "campsverso.office.staff.summoned.v1": T.OfficeStaffSummonedV1;
  "campsverso.office.ticket.accepted.v1": T.OfficeTicketAcceptedV1;
  "campsverso.office.ticket.approved.v1": T.OfficeTicketApprovedV1;
  "campsverso.office.ticket.archived.v1": T.OfficeTicketArchivedV1;
  "campsverso.office.ticket.created.v1": T.OfficeTicketCreatedV1;
  "campsverso.office.ticket.delivered.v1": T.OfficeTicketDeliveredV1;
  "campsverso.office.ticket.escalated.v1": T.OfficeTicketEscalatedV1;
  "campsverso.office.ticket.parked.v1": T.OfficeTicketParkedV1;
  "campsverso.office.ticket.pr_closed.v1": T.OfficeTicketPrClosedV1;
  "campsverso.office.ticket.pr_merged.v1": T.OfficeTicketPrMergedV1;
  "campsverso.office.ticket.pr_opened.v1": T.OfficeTicketPrOpenedV1;
  "campsverso.office.ticket.pr_reviewed.v1": T.OfficeTicketPrReviewedV1;
  "campsverso.office.ticket.pr_updated.v1": T.OfficeTicketPrUpdatedV1;
  "campsverso.office.ticket.released.v1": T.OfficeTicketReleasedV1;
  "campsverso.office.ticket.returned.v1": T.OfficeTicketReturnedV1;
  "campsverso.office.ticket.returned.v2": T.OfficeTicketReturnedV2;
  "campsverso.office.ticket.split.v1": T.OfficeTicketSplitV1;
  "campsverso.office.ticket.stuck.v1": T.OfficeTicketStuckV1;
  "campsverso.office.ticket.taken.v1": T.OfficeTicketTakenV1;
  "campsverso.office.visit.closed.v1": T.OfficeVisitClosedV1;
  "campsverso.office.visit.opened.v1": T.OfficeVisitOpenedV1;
  "campsverso.ops.budget.exceeded.v1": T.OpsBudgetExceededV1;
  "campsverso.ops.budget.exceeded.v2": T.OpsBudgetExceededV2;
  "campsverso.ops.budget.exceeded.v3": T.OpsBudgetExceededV3;
  "campsverso.ops.budget.limits_changed.v1": T.OpsBudgetLimitsChangedV1;
  "campsverso.ops.budget.threshold_reached.v1": T.OpsBudgetThresholdReachedV1;
  "campsverso.ops.budget.threshold_reached.v2": T.OpsBudgetThresholdReachedV2;
  "campsverso.ops.budget.threshold_reached.v3": T.OpsBudgetThresholdReachedV3;
  "campsverso.ops.minds.switched.v1": T.OpsMindsSwitchedV1;
  "campsverso.perception.delivered.v1": T.PerceptionDeliveredV1;
  "campsverso.perception.updated.v1": T.PerceptionUpdatedV1;
  "campsverso.rules.effect_applied.v1": T.RulesEffectAppliedV1;
  "campsverso.rules.loaded.v1": T.RulesLoadedV1;
  "campsverso.rules.toggled.v1": T.RulesToggledV1;
  "campsverso.workshop.computer.changed.v1": T.WorkshopComputerChangedV1;
  "campsverso.workshop.robot_called.v1": T.WorkshopRobotCalledV1;
  "campsverso.workshop.robot_started.v1": T.WorkshopRobotStartedV1;
  "campsverso.workshop.session_finished.v1": T.WorkshopSessionFinishedV1;
  "campsverso.workshop.step.v1": T.WorkshopStepV1;
  "campsverso.workshop.step.v2": T.WorkshopStepV2;
  "campsverso.world.clock.caught_up.v1": T.WorldClockCaughtUpV1;
  "campsverso.world.clock.jumped.v1": T.WorldClockJumpedV1;
  "campsverso.world.clock.mode_changed.v1": T.WorldClockModeChangedV1;
  "campsverso.world.clock.paused.v1": T.WorldClockPausedV1;
  "campsverso.world.clock.phase_changed.v1": T.WorldClockPhaseChangedV1;
  "campsverso.world.clock.resumed.v1": T.WorldClockResumedV1;
  "campsverso.world.clock.scale_changed.v1": T.WorldClockScaleChangedV1;
  "campsverso.world.clock.season_changed.v1": T.WorldClockSeasonChangedV1;
  "campsverso.world.clock.stepped.v1": T.WorldClockSteppedV1;
  "campsverso.world.command.rejected.v1": T.WorldCommandRejectedV1;
  "campsverso.world.entity.despawned.v1": T.WorldEntityDespawnedV1;
  "campsverso.world.entity.move_interrupted.v1": T.WorldEntityMoveInterruptedV1;
  "campsverso.world.entity.moved.v1": T.WorldEntityMovedV1;
  "campsverso.world.entity.spawned.v1": T.WorldEntitySpawnedV1;
  "campsverso.world.entity.state_changed.v1": T.WorldEntityStateChangedV1;
  "campsverso.world.entity.stored.v1": T.WorldEntityStoredV1;
  "campsverso.world.item.consumed.v1": T.WorldItemConsumedV1;
  "campsverso.world.item.created.v1": T.WorldItemCreatedV1;
  "campsverso.world.item.transferred.v1": T.WorldItemTransferredV1;
  "campsverso.world.need.changed.v1": T.WorldNeedChangedV1;
  "campsverso.world.need.threshold_crossed.v1": T.WorldNeedThresholdCrossedV1;
  "campsverso.world.session.started.v1": T.WorldSessionStartedV1;
  "campsverso.world.session.started.v2": T.WorldSessionStartedV2;
  "campsverso.world.snapshot.created.v1": T.WorldSnapshotCreatedV1;
  "campsverso.world.version.changed.v1": T.WorldVersionChangedV1;
  "campsverso.world.weather.changed.v1": T.WorldWeatherChangedV1;
}

/** Envelope com o payload tipado pelo tipo do evento ou comando (união discriminada por `type`). */
export type Envelope<K extends ContractTypeName = ContractTypeName> = {
  [P in K]: Omit<T.EnvelopeV1, "type" | "data"> & { readonly type: P; readonly data: PayloadByType[P] };
}[K];

/** Assunto NATS de um tipo de evento ou comando (catálogo §1.1). */
export function subject(type: ContractTypeName, worldid: string, avatarId?: string): string {
  const info: ContractTypeInfo = CONTRACT_TYPES[type];
  const name = type.slice("campsverso.".length);
  if (info.kind === "command") {
    return `campsverso.${worldid}.${name}`;
  }
  if (info.visibility === "agent") {
    if (avatarId === undefined) {
      throw new Error(`${type} tem visibilidade agent e exige avatarId`);
    }
    return `campsverso.${worldid}.agent.${avatarId}.${name}`;
  }
  return `campsverso.${worldid}.${info.visibility}.${name}`;
}
