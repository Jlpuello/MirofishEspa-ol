"""
Rutas de API asociadas a grafos
Utiliza un mecanismo de contexto de proyecto y persistencia de estado en el servidor
"""

import os
import traceback
import threading
from flask import request, jsonify, g

from . import graph_bp
from ..config import Config
from ..services.ontology_generator import OntologyGenerator
from ..services.graph_builder import GraphBuilderService
from ..services.text_processor import TextProcessor
from ..utils.file_parser import FileParser
from ..utils.logger import get_logger
from ..utils.locale import t, get_locale, set_locale
from ..models.task import TaskManager, TaskStatus
from ..models.project import ProjectManager, ProjectStatus
from ..utils.firebase_auth import require_auth, get_user_api_keys

# Obtener logger
logger = get_logger('mirofish.api')


def allowed_file(filename: str) -> bool:
    """Verificar si la extensión del archivo está permitida"""
    if not filename or '.' not in filename:
        return False
    ext = os.path.splitext(filename)[1].lower().lstrip('.')
    return ext in Config.ALLOWED_EXTENSIONS


# ============== ENDPOINTS DE GESTIÓN DE PROYECTOS ==============

@graph_bp.route('/project/<project_id>', methods=['GET'])
@require_auth
def get_project(project_id: str):
    """
    Obtener detalles del proyecto
    """
    project = ProjectManager.get_project(project_id)
    
    if not project:
        return jsonify({
            "success": False,
            "error": t('api.projectNotFound', id=project_id)
        }), 404

    return jsonify({
        "success": True,
        "data": project.to_dict()
    })


@graph_bp.route('/project/list', methods=['GET'])
@require_auth
def list_projects():
    """
    Listar todos los proyectos del estudiante autenticado
    """
    user_id = g.user.get('uid')
    limit = request.args.get('limit', 50, type=int)
    projects = ProjectManager.list_projects(limit=limit, user_id=user_id)
    
    return jsonify({
        "success": True,
        "data": [p.to_dict() for p in projects],
        "count": len(projects)
    })


@graph_bp.route('/project/<project_id>', methods=['DELETE'])
def delete_project(project_id: str):
    """
    Eliminar proyecto
    """
    success = ProjectManager.delete_project(project_id)
    
    if not success:
        return jsonify({
            "success": False,
            "error": t('api.projectDeleteFailed', id=project_id)
        }), 404

    return jsonify({
        "success": True,
        "message": t('api.projectDeleted', id=project_id)
    })


@graph_bp.route('/project/<project_id>/reset', methods=['POST'])
def reset_project(project_id: str):
    """
    Restablecer estado del proyecto (para reconstrucción del grafo)
    """
    project = ProjectManager.get_project(project_id)
    
    if not project:
        return jsonify({
            "success": False,
            "error": t('api.projectNotFound', id=project_id)
        }), 404

    # Restablecer a estado de ontología generada
    if project.ontology:
        project.status = ProjectStatus.ONTOLOGY_GENERATED
    else:
        project.status = ProjectStatus.CREATED
    
    project.graph_id = None
    project.graph_build_task_id = None
    project.error = None
    ProjectManager.save_project(project)
    
    return jsonify({
        "success": True,
        "message": t('api.projectReset', id=project_id),
        "data": project.to_dict()
    })


# ============== ENDPOINT 1: SUBIR ARCHIVOS Y GENERAR ONTOLOGÍA ==============

@graph_bp.route('/ontology/generate', methods=['POST'])
@require_auth
def generate_ontology():
    """
    Endpoint 1: Subir archivos, analizar contenido y generar definición de ontología
    """
    try:
        user_id = g.user.get('uid')
        logger.info(f"=== Iniciando generación de ontología para el usuario {user_id} ===")
        
        # Obtener parámetros
        simulation_requirement = request.form.get('simulation_requirement', '')
        project_name = request.form.get('project_name', 'Unnamed Project')
        additional_context = request.form.get('additional_context', '')
        
        if not simulation_requirement:
            return jsonify({
                "success": False,
                "error": t('api.requireSimulationRequirement')
            }), 400
        
        # Obtener archivos subidos
        uploaded_files = request.files.getlist('files')
        if not uploaded_files or all(not f.filename for f in uploaded_files):
            return jsonify({
                "success": False,
                "error": t('api.requireFileUpload')
            }), 400
        
        # Crear proyecto asociado al estudiante
        project = ProjectManager.create_project(name=project_name, user_id=user_id)
        project.simulation_requirement = simulation_requirement
        logger.info(f"Proyecto creado: {project.project_id} (user_id: {user_id})")
        
        # Guardar archivo y extraer texto
        document_texts = []
        all_text = ""
        
        for file in uploaded_files:
            if file and file.filename and allowed_file(file.filename):
                file_info = ProjectManager.save_file_to_project(
                    project.project_id, 
                    file, 
                    file.filename
                )
                project.files.append({
                    "filename": file_info["original_filename"],
                    "size": file_info["size"]
                })
                
                text = FileParser.extract_text(file_info["path"])
                text = TextProcessor.preprocess_text(text)
                document_texts.append(text)
                all_text += f"\n\n=== {file_info['original_filename']} ===\n{text}"
        
        if not document_texts:
            ProjectManager.delete_project(project.project_id)
            return jsonify({
                "success": False,
                "error": t('api.noDocProcessed')
            }), 400
        
        # Guardar el texto extraído
        project.total_text_length = len(all_text)
        ProjectManager.save_extracted_text(project.project_id, all_text)
        
        # Generar ontología usando las credenciales del usuario (o recuperar de Redis Checkpoint)
        from ..utils.redis_client import redis_client
        cache_key_ontology = f"ontology:{project.project_id}"
        cached_ontology = redis_client.get_checkpoint("graph_ontology", project.project_id)
        
        if cached_ontology and isinstance(cached_ontology, dict):
            logger.info(f"Caché hit / Checkpoint (Redis) recuperado para ontología del proyecto: {project.project_id}")
            ontology = cached_ontology
        else:
            logger.info("Llamando al LLM del estudiante para generar ontología...")
            from ..utils.firebase_auth import get_llm_client_for_user
            llm_client = get_llm_client_for_user(user_id)
            
            generator = OntologyGenerator(llm_client=llm_client)
            ontology = generator.generate(
                document_texts=document_texts,
                simulation_requirement=simulation_requirement,
                additional_context=additional_context if additional_context else None
            )
            redis_client.set_checkpoint("graph_ontology", project.project_id, ontology)
        
        # Guardar ontología en el proyecto
        entity_count = len(ontology.get("entity_types", []))
        edge_count = len(ontology.get("edge_types", []))
        logger.info(f"Generación de ontología finalizada: {entity_count} tipos de entidades, {edge_count} tipos de relaciones")
        
        project.ontology = {
            "entity_types": ontology.get("entity_types", []),
            "edge_types": ontology.get("edge_types", [])
        }
        project.analysis_summary = ontology.get("analysis_summary", "")
        project.status = ProjectStatus.ONTOLOGY_GENERATED
        ProjectManager.save_project(project)
        logger.info(f"=== Generación de ontología completada === ID de proyecto: {project.project_id}")
        
        return jsonify({
            "success": True,
            "data": {
                "project_id": project.project_id,
                "project_name": project.name,
                "ontology": project.ontology,
                "analysis_summary": project.analysis_summary,
                "files": project.files,
                "total_text_length": project.total_text_length
            }
        })
        
    except Exception as e:
        logger.error(f"Error al generar ontología: {str(e)}\n{traceback.format_exc()}")
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500


# ============== ENDPOINT 2: CONSTRUIR GRAFO ==============

@graph_bp.route('/build', methods=['POST'])
@require_auth
def build_graph():
    """
    Endpoint 2: Construir grafo de conocimiento en base al project_id
    """
    try:
        user_id = g.user.get('uid')
        logger.info(f"=== Iniciando construcción del grafo para el usuario {user_id} ===")
        
        # Procesar solicitud
        data = request.get_json() or {}
        project_id = data.get('project_id')
        
        if not project_id:
            return jsonify({
                "success": False,
                "error": t('api.requireProjectId')
            }), 400
        
        # Obtener proyecto
        project = ProjectManager.get_project(project_id)
        if not project:
            return jsonify({
                "success": False,
                "error": t('api.projectNotFound', id=project_id)
            }), 404

        # Verificar estado del proyecto
        force = data.get('force', False)
        
        if project.status == ProjectStatus.CREATED:
            return jsonify({
                "success": False,
                "error": t('api.ontologyNotGenerated')
            }), 400
        
        if project.status == ProjectStatus.GRAPH_BUILDING and not force:
            return jsonify({
                "success": False,
                "error": t('api.graphBuilding'),
                "task_id": project.graph_build_task_id
            }), 400
        
        if force and project.status in [ProjectStatus.GRAPH_BUILDING, ProjectStatus.FAILED, ProjectStatus.GRAPH_COMPLETED]:
            project.status = ProjectStatus.ONTOLOGY_GENERATED
            project.graph_id = None
            project.graph_build_task_id = None
            project.error = None
        
        graph_name = data.get('graph_name', project.name or 'MiroFish Graph')
        chunk_size = data.get('chunk_size', project.chunk_size or Config.DEFAULT_CHUNK_SIZE)
        chunk_overlap = data.get('chunk_overlap', project.chunk_overlap or Config.DEFAULT_CHUNK_OVERLAP)
        
        project.chunk_size = chunk_size
        project.chunk_overlap = chunk_overlap
        
        text = ProjectManager.get_extracted_text(project_id)
        if not text:
            return jsonify({
                "success": False,
                "error": t('api.textNotFound')
            }), 400
        
        ontology = project.ontology
        if not ontology:
            return jsonify({
                "success": False,
                "error": t('api.ontologyNotFound')
            }), 400
        
        task_manager = TaskManager()
        task_id = task_manager.create_task(f"Construir grafo: {graph_name}")
        
        project.status = ProjectStatus.GRAPH_BUILDING
        project.graph_build_task_id = task_id
        ProjectManager.save_project(project)
        
        current_locale = get_locale()
        
        # Recuperar API Keys del usuario en el hilo principal HTTP antes de lanzar el hilo en segundo plano
        user_keys = get_user_api_keys(user_id)
        user_zep_key = user_keys.get('zep_api_key')

        # Iniciar tarea en segundo plano usando la clave de Zep del usuario
        def build_task():
            set_locale(current_locale)
            build_logger = get_logger('mirofish.build')
            try:
                build_logger.info(f"[{task_id}] Iniciando construcción del grafo...")
                task_manager.update_task(
                    task_id, 
                    status=TaskStatus.PROCESSING,
                    message=t('progress.initGraphService')
                )
                
                builder = GraphBuilderService(api_key=user_zep_key)
                
                # Dividir en fragmentos
                task_manager.update_task(
                    task_id,
                    message=t('progress.textChunking'),
                    progress=5
                )
                chunks = TextProcessor.split_text(
                    text, 
                    chunk_size=chunk_size, 
                    overlap=chunk_overlap
                )
                total_chunks = len(chunks)
                
                # Crear grafo en Zep
                task_manager.update_task(
                    task_id,
                    message=t('progress.creatingZepGraph'),
                    progress=10
                )
                graph_id = builder.create_graph(name=graph_name)
                
                # Actualizar el graph_id en el proyecto
                project.graph_id = graph_id
                ProjectManager.save_project(project)
                
                # Establecer la ontología
                task_manager.update_task(
                    task_id,
                    message=t('progress.settingOntology'),
                    progress=15
                )
                builder.set_ontology(graph_id, ontology)
                
                # Callback de progreso
                def add_progress_callback(msg, progress_ratio):
                    progress = 15 + int(progress_ratio * 40)  # 15% - 55%
                    task_manager.update_task(
                        task_id,
                        message=msg,
                        progress=progress
                    )
                
                task_manager.update_task(
                    task_id,
                    message=t('progress.addingChunks', count=total_chunks),
                    progress=15
                )
                
                episode_uuids = builder.add_text_batches(
                    graph_id, 
                    chunks,
                    batch_size=3,
                    progress_callback=add_progress_callback
                )
                
                # Esperar procesamiento de Zep
                task_manager.update_task(
                    task_id,
                    message=t('progress.waitingZepProcess'),
                    progress=55
                )
                
                def wait_progress_callback(msg, progress_ratio):
                    progress = 55 + int(progress_ratio * 35)  # 55% - 90%
                    task_manager.update_task(
                        task_id,
                        message=msg,
                        progress=progress
                    )
                
                builder._wait_for_episodes(episode_uuids, wait_progress_callback)
                
                # Obtener datos del grafo
                task_manager.update_task(
                    task_id,
                    message=t('progress.fetchingGraphData'),
                    progress=95
                )
                graph_data = builder.get_graph_data(graph_id)
                
                # Actualizar estado del proyecto
                project.status = ProjectStatus.GRAPH_COMPLETED
                ProjectManager.save_project(project)
                
                node_count = graph_data.get("node_count", 0)
                edge_count = graph_data.get("edge_count", 0)
                build_logger.info(f"[{task_id}] Construcción del grafo completada: graph_id={graph_id}, nodos={node_count}, relaciones={edge_count}")
                
                # Finalizar tarea
                task_manager.update_task(
                    task_id,
                    status=TaskStatus.COMPLETED,
                    message=t('progress.graphBuildComplete'),
                    progress=100,
                    result={
                        "project_id": project_id,
                        "graph_id": graph_id,
                        "node_count": node_count,
                        "edge_count": edge_count,
                        "chunk_count": total_chunks
                    }
                )
                
            except Exception as e:
                # Actualizar estado del proyecto a fallido
                build_logger.error(f"[{task_id}] Error al construir el grafo: {str(e)}")
                build_logger.debug(traceback.format_exc())
                
                project.status = ProjectStatus.FAILED
                project.error = str(e)
                ProjectManager.save_project(project)
                
                task_manager.update_task(
                    task_id,
                    status=TaskStatus.FAILED,
                    message=t('progress.buildFailed', error=str(e)),
                    error=traceback.format_exc()
                )
        
        # Iniciar hilo de ejecución en segundo plano
        thread = threading.Thread(target=build_task, daemon=True)
        thread.start()
        
        return jsonify({
            "success": True,
            "data": {
                "project_id": project_id,
                "task_id": task_id,
                "message": t('api.graphBuildStarted', taskId=task_id)
            }
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500


# ============== ENDPOINTS DE CONSULTA DE TAREAS ==============

@graph_bp.route('/task/<task_id>', methods=['GET'])
@require_auth
def get_task(task_id: str):
    """
    Consultar estado de tarea
    """
    task = TaskManager().get_task(task_id)
    
    if not task:
        return jsonify({
            "success": False,
            "error": t('api.taskNotFound', id=task_id)
        }), 404
    
    return jsonify({
        "success": True,
        "data": task.to_dict()
    })


@graph_bp.route('/tasks', methods=['GET'])
@require_auth
def list_tasks():
    """
    Listar todas las tareas
    """
    tasks = TaskManager().list_tasks()
    
    return jsonify({
        "success": True,
        "data": [t.to_dict() for t in tasks],
        "count": len(tasks)
    })


# ============== ENDPOINTS DE DATOS DE GRAFO ==============

@graph_bp.route('/data/<graph_id>', methods=['GET'])
@require_auth
def get_graph_data(graph_id: str):
    """
    Obtener datos del grafo (nodos y relaciones)
    """
    try:
        user_id = g.user.get('uid')
        from ..utils.firebase_auth import get_graph_builder_for_user
        builder = get_graph_builder_for_user(user_id)
        graph_data = builder.get_graph_data(graph_id)
        
        return jsonify({
            "success": True,
            "data": graph_data
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500


@graph_bp.route('/delete/<graph_id>', methods=['DELETE'])
@require_auth
def delete_graph(graph_id: str):
    """
    Eliminar grafo Zep
    """
    try:
        user_id = g.user.get('uid')
        from ..utils.firebase_auth import get_graph_builder_for_user
        builder = get_graph_builder_for_user(user_id)
        builder.delete_graph(graph_id)
        
        return jsonify({
            "success": True,
            "message": t('api.graphDeleted', id=graph_id)
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500

