#!/usr/bin/env python3
"""Sin insultos en lo que publica Soda (3/12/2026).

Los escándalos y errores de los funcionarios se cuentan con dureza, con hechos y fuentes, pero nunca se insulta.
El control frena insultos y adjetivos agraviantes en placas, portada y copy. No mira lo que va entre comillas,
porque una cita textual de otra persona es información. Calificar de "corrupto", "ladrón" o "delincuente" a
alguien sin condena es una acusación que nos expone: se cuentan los hechos y la causa.
"""
import re

INSULTOS = re.compile(r"\b(" + "|".join([
    r"hij[oa]s? de (una )?puta", r"hdp", r"pelotud[oa]s?", r"bolud[oa]s?", r"forr[oa]s?", r"sorete", r"mierda",
    r"idiotas?", r"imb[eé]cil(es)?", r"est[uú]pid[oa]s?", r"in[uú]til(es)?", r"inept[oa]s?", r"tarad[oa]s?",
    r"mog[oó]lic[oa]s?", r"retrasad[oa]s?", r"enferm[oa]s? mental(es)?", r"psic[oó]pata", r"loc[oa] de mierda",
    r"garcas?", r"chant(a|as)", r"chorr[oa]s?", r"ladr[oó]n(es|a)?", r"corrupt[oa]s?", r"delincuentes?",
    r"mafios[oa]s?", r"rata(s)?", r"lacras?", r"basuras?", r"escorias?", r"cipay[oa]s?", r"vendepatrias?",
    r"traidor(es|a)?", r"payas[oa]s?", r"nazis?", r"fach[oa]s?", r"cag[oó]n(es|a)?", r"mentiros[oa]s?",
    r"caradura", r"sinverg[uü]enzas?",
]) + r")\b", re.I)

COMILLAS = re.compile(r"“[^”]*”|\"[^\"]*\"|«[^»]*»")


def buscar(texto):
    """El primer insulto fuera de una cita textual, o None."""
    m = INSULTOS.search(COMILLAS.sub(" ", str(texto or "").replace("*", "")))
    return m.group(0) if m else None
