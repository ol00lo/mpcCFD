#include "fvCFD.H"

scalar uexact_func(vector p){
    const scalar x = p.x();
    const scalar y = p.y();
    return std::sin(10*x*x)*std::cos(5*y + 1);
}

scalar f_func(vector p){
    const scalar x = p.x();
    const scalar y = p.y();
    return -std::cos(5*y + 1)*(20*std::cos(10*x*x) 
            - 400*x*x*std::sin(10*x*x)) + 25*std::sin(10*x*x)*std::cos(5*y + 1);
}

vector du_func(vector p){
    const scalar x = p.x();
    const scalar y = p.y();
    return vector{
        20*x*std::cos(10*x*x)*std::cos(5*y + 1),
        -5*std::sin(10*x*x)*std::sin(5*y+1),
        0.0
    };
}

int main(int argc, char *argv[])
{
    #include "setRootCase.H"
    #include "createTime.H"
    #include "createMesh.H"

    // u
    volScalarField u
    (
        IOobject("u", runTime.timeName(), mesh,
                 IOobject::MUST_READ, IOobject::AUTO_WRITE),
        mesh
    );
    // boundary conditions
    forAll(u.boundaryField(), patchi)
    {
        const fvPatch& p = u.boundaryField()[patchi].patch();
        const vectorField& Cf = p.Cf();
        auto& ref = u.boundaryFieldRef()[patchi];

        if (p.name() == "left" || p.name() == "right")
        {
            forAll(ref, facei)
            {
                ref[facei] = uexact_func(Cf[facei]);
            }
            ref.evaluate();
        } else if (p.name() == "top"){
            auto& gradU = refCast<fixedGradientFvPatchScalarField>(ref);
            scalarField& grad = gradU.gradient();
            forAll(grad, facei)
            {
                grad[facei] = du_func(Cf[facei]).y();
            }
        } else if (p.name() == "bottom"){
            auto& gradU = refCast<fixedGradientFvPatchScalarField>(ref);
            scalarField& grad = gradU.gradient();
            forAll(grad, facei)
            {
                grad[facei] = -du_func(Cf[facei]).y();
            }
        }
    }

    // f = -laplacian(u_exact)
    volScalarField f
    (
        IOobject("f", runTime.timeName(), mesh, IOobject::NO_READ, IOobject::NO_WRITE),
        mesh,
        dimensionedScalar("f", dimless/dimArea, 0.0)
    );
    {
        const volVectorField& C = mesh.C();
        forAll(C, celli)
        {
            f[celli] = f_func(C[celli]);
        }
    }

    // compute -laplacian(u) = f
    fvScalarMatrix uEqn
    (
        -fvm::laplacian(u) == f
    );
    uEqn.solve();

    // compute norm
    {
        scalar sumErr2 = 0;
        scalar sumVol = 0;
        const volVectorField& C = mesh.C();
        forAll(C, celli)
        {
            const scalar uExact = uexact_func(C[celli]);
            const scalar dV = mesh.V()[celli];
            sumErr2 += sqr(u[celli] - uExact)*dV;
            sumVol += dV;
        }
        int ncells = mesh.nCells();

        Info << "N Cells / L2 error: " << endl;
        Info << ncells << " " << std::sqrt(sumErr2/sumVol) << endl;
    }

    // draw solution
    runTime++;
    runTime.write();

    Info << "DONE" << endl;
    return 0;
}
