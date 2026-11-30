#include "../include/SeletorDicionarioTiss.h"
#include "../include/PeriodoTiss.h"

PeriodoDicionarioTiss
SeletorDicionarioTiss::selecionar(
    const ContextoTiss& contexto
) const
{
    const std::string& competencia =
        contexto.getCompetencia();

    if (competencia < COMPETENCIA_INICIAL_TISS_2023)
    {
        return PeriodoDicionarioTiss::ATE_2022;
    }

    return PeriodoDicionarioTiss::A_PARTIR_2023;
}
